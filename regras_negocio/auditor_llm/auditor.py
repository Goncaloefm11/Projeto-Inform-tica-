"""Auditoria Gemini com resposta estruturada e contexto recuperado."""

from __future__ import annotations

import os
from typing import Iterable

from dotenv import load_dotenv

from ..models import AuditoriaResultado, RegraAST, ast_para_dict


class AuditorLLM:
    def __init__(self, cliente=None, modelos: Iterable[str] = ("gemini-3.5-flash-lite",)):
        self.modelos = tuple(modelos)
        if cliente is not None:
            self.cliente = cliente
        else:
            load_dotenv()
            self.cliente = None
            if os.getenv("GEMINI_API_KEY"):
                from google import genai
                self.cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    def auditar(self, frase: str, ast: RegraAST, contexto: str = "") -> AuditoriaResultado:
        if not self.cliente:
            return AuditoriaResultado(status="AVISO", confianca=0, motivo="GEMINI_API_KEY não configurada.")
        from google.genai import types
        prompt = (
            "És um auditor de regras de negócio em Português Controlado. O parser fornece apenas "
            "âncoras: sujeito e verbo/ação. Usa a frase original para interpretar a semântica e "
            "extrair restrições complexas. Devolve NOK se o sujeito for indeterminado, se o recurso "
            "for vago, se faltar escopo/condição temporal relevante ou se a regra contradizer o contexto. "
            "Nunca inventes entidades; justifica sempre a decisão em português.\n"
            f"Frase original: {frase}\n"
            f"Âncoras do parser: sujeito={ast.sujeito!r}, verbo={ast.acao!r}, "
            f"modalidade_flag={ast.modalidade.value!r}, recurso={ast.recurso!r}\n"
            f"AST parcial: {ast_para_dict(ast)}\nContexto do domínio:\n{contexto}"
        )
        ultimo_erro = "erro desconhecido"
        for modelo in self.modelos:
            try:
                resposta = self.cliente.models.generate_content(
                    model=modelo, contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=AuditoriaResultado,
                    ),
                )
                if hasattr(resposta, "parsed") and resposta.parsed:
                    resultado = AuditoriaResultado.model_validate(resposta.parsed)
                else:
                    resultado = AuditoriaResultado.model_validate_json(resposta.text)
                return self._aplicar_guardas(resultado, ast)
            except Exception as exc:
                ultimo_erro = str(exc)
        return AuditoriaResultado(status="ERRO", confianca=0, motivo=f"Falha na auditoria Gemini: {ultimo_erro}")

    @staticmethod
    def _aplicar_guardas(resultado: AuditoriaResultado, ast: RegraAST) -> AuditoriaResultado:
        """Impede que o LLM aceite uma regra que o parser marcou como perigosa."""
        alertas_criticos = [a for a in ast.alertas if "indeterminado" in a or "excessivamente genérica" in a]
        if resultado.status == "OK" and alertas_criticos:
            return resultado.model_copy(
                update={
                    "status": "NOK",
                    "confianca": min(resultado.confianca, 50),
                    "motivo": " ; ".join(alertas_criticos),
                    "categorias": list(dict.fromkeys([*resultado.categorias, "GENERICA_OU_AMBIGUA"])),
                }
            )
        return resultado
