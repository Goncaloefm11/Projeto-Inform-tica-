from __future__ import annotations
import re
from typing import Any
from ..models import Modalidade, RegraAST

SINONIMOS = {
    "apagar": "ELIMINAR", "remover": "ELIMINAR", "eliminar": "ELIMINAR",
    "enviar": "ENVIAR", "mandar": "ENVIAR", "aprovar": "APROVAR",
    "mostrar": "MOSTRAR", "visualizar": "MOSTRAR", "consultar": "CONSULTAR",
}
MARCADORES_CONDICAO = ("se ", "quando ", "caso ")
MARCADORES_TEMPO = (" no último ", " na última ", " durante ", " até ")


class ParserSimbolico:
    """Extrai uma AST sem depender de índices lineares frágeis.

    A análise de dependências usa subárvores (`token.subtree`) e padrões
    semanticos; a heurística textual permite executar o projeto sem o modelo
    spaCy, tornando os testes reproduzíveis em CI.
    """

    def __init__(self, modelo: str = "pt_core_news_sm"):
        self.modelo = modelo
        self.nlp = None
        try:
            import spacy
            self.nlp = spacy.load(modelo)
        except (ImportError, OSError):
            pass

    def analisar(self, frase: str) -> RegraAST:
        texto = " ".join(frase.split())
        if self.nlp is not None:
            return self._analisar_dependencias(texto)
        return self._analisar_controlado(texto)

    def _analisar_dependencias(self, texto: str) -> RegraAST:
        doc = self.nlp(texto)
        sujeito = self._subtree_text(next((t for t in doc if "subj" in t.dep_), None))
        verbo_modal = next((t for t in doc if self._e_modal(t.text, t.lemma_)), None)
        modalidade = Modalidade.DESCONHECIDA
        if verbo_modal:
            negado = any(t.lemma_.lower() in {"não", "nunca"} for t in doc)
            if verbo_modal.lemma_.lower() == "poder" or verbo_modal.text.lower().startswith("pode"):
                modalidade = Modalidade.PROIBICAO if negado else Modalidade.PERMISSAO
            else:
                modalidade = Modalidade.PROIBICAO if negado else Modalidade.OBRIGACAO
        verbo = next(
            (t for t in doc if t.pos_ == "VERB" and t.i != getattr(verbo_modal, "i", -1)
             and not self._e_modal(t.text, t.lemma_)),
            None,
        )
        recurso = next((self._subtree_text(c) for c in verbo.children if c.dep_ in {"obj", "obl"}), None) if verbo else None
        condicao = next((self._subtree_text(t) for t in doc if t.dep_ in {"advcl", "ccomp"} and any(c.text.lower() in {"se", "quando", "caso"} for c in t.children)), None)
        restricao = self._extrair_restricao_textual(recurso)
        if restricao and recurso:
            recurso = re.split(
                r"\s+(?=(?:superior(?:es)?|inferior(?:es)?|maior(?:es)?|menor(?:es)?|com|sem)\b)",
                recurso, maxsplit=1, flags=re.I
            )[0]
        return RegraAST(
            sujeito=sujeito, modalidade=modalidade,
            flags=self._flags(modalidade),
            acao=SINONIMOS.get(verbo.lemma_.lower(), verbo.lemma_.upper()) if verbo else None,
            recurso=recurso, restricao=restricao, condicao=condicao,
            contexto_temporal=self._tempo_text(texto),
            entidades={e.label_: [e.text] for e in doc.ents},
            alertas=self._alertas(sujeito, modalidade, verbo, restricao, condicao, self._tempo_text(texto)),
        )

    @staticmethod
    def _subtree_text(token) -> str | None:
        return " ".join(t.text for t in token.subtree).strip() if token else None

    @staticmethod
    def _extrair_restricao_textual(recurso: str | None) -> str | None:
        if not recurso:
            return None
        match = re.search(
            r"\b(superior(?:es)?|inferior(?:es)?|maior(?:es)?|menor(?:es)?|com|sem)\b.+",
            recurso, flags=re.I
        )
        return match.group(0).strip(" .,") if match else None

    def _analisar_controlado(self, texto: str) -> RegraAST:
        lower = texto.lower()
        sujeito_match = re.match(r"^(o|a|os|as|um|uma)\s+[^ ]+", lower)
        sujeito = sujeito_match.group(0) if sujeito_match else ("alguém" if lower.startswith("alguém") else None)
        negacao = bool(re.search(r"\b(não|nunca)\b", lower))
        if re.search(r"\b(pode|podem)\b", lower):
            modalidade = Modalidade.PROIBICAO if negacao else Modalidade.PERMISSAO
        elif re.search(r"\b(deve(?:-se)?|devem|tem de|têm de)\b", lower):
            modalidade = Modalidade.PROIBICAO if negacao else Modalidade.OBRIGACAO
        else:
            modalidade = Modalidade.DESCONHECIDA
        verbo_match = re.search(r"\b(apagar|remover|eliminar|enviar|mandar|aprovar|mostrar|visualizar|consultar)\b", lower)
        acao = SINONIMOS.get(verbo_match.group(1)) if verbo_match else None
        inicio_recurso = verbo_match.end() if verbo_match else -1
        resto = texto[inicio_recurso:].strip(" .") if inicio_recurso >= 0 else ""
        condicao = self._extrair_condicao(resto)
        tempo = self._tempo_text(texto)
        recurso = re.split(r"\b(se|quando|caso|no último|na última|durante|até)\b", resto, maxsplit=1, flags=re.I)[0].strip(" ,.")
        recurso = recurso or None
        restricao = None
        if recurso and re.search(r"\b(superior|inferior|maior|menor|com|sem)\b", recurso, re.I):
            partes = re.split(r"\s+(?=(?:superior(?:es)?|inferior(?:es)?|maior(?:es)?|menor(?:es)?|com|sem)\b)", recurso, maxsplit=1, flags=re.I)
            recurso, restricao = partes[0], partes[1] if len(partes) > 1 else None
        return RegraAST(sujeito=sujeito, modalidade=modalidade, acao=acao,
                        flags=self._flags(modalidade),
                        recurso=recurso, restricao=restricao, condicao=condicao,
                        contexto_temporal=tempo,
                        alertas=self._alertas(sujeito, modalidade, verbo_match, restricao, condicao, tempo))

    @staticmethod
    def _extrair_condicao(texto: str) -> str | None:
        match = re.search(r"\b(se|quando|caso)\b(.+)", texto, re.I)
        return match.group(0).strip(" .") if match else None

    @staticmethod
    def _tempo_text(texto: str) -> str | None:
        match = re.search(r"\b(no último|na última|durante|até)\b[^,.]*", texto, re.I)
        return match.group(0).strip(" .") if match else None

    @staticmethod
    def _alertas(sujeito: Any, modalidade: Modalidade, verbo: Any,
                 restricao: str | None = None, condicao: str | None = None,
                 contexto_temporal: str | None = None) -> list[str]:
        alertas = []
        if not sujeito:
            alertas.append("Sujeito não identificado.")
        elif str(sujeito).lower() in {"alguém", "qualquer pessoa", "ele", "ela", "eles", "elas"}:
            alertas.append("Sujeito indeterminado ou ambíguo; requer validação humana.")
        if modalidade == Modalidade.DESCONHECIDA:
            alertas.append("Modalidade deôntica não identificada.")
        if verbo is None:
            alertas.append("Ação não identificada.")
        if not any((restricao, condicao, contexto_temporal)):
            alertas.append(
                "Aviso: Regra de acesso excessivamente genérica. "
                "Faltam restrições temporais ou de escopo."
            )
        return alertas

    @staticmethod
    def _flags(modalidade: Modalidade) -> list[str]:
        return [] if modalidade == Modalidade.DESCONHECIDA else [modalidade.value]

    @staticmethod
    def _e_modal(texto: str, lema: str) -> bool:
        texto, lema = texto.lower(), lema.lower()
        return lema in {"poder", "dever", "ter"} or texto in {"pode-se", "deve-se", "tem-de"}
