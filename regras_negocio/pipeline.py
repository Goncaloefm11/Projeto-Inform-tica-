from __future__ import annotations
from pathlib import Path
from .auditor_llm import AuditorLLM
from .contexto import RecuperadorContexto
from .models import RegraAST
from .parser_simbolico import ParserSimbolico


def analisar_regra(
    frase: str,
    parser: ParserSimbolico | None = None,
    auditor: AuditorLLM | None = None,
    recuperador: RecuperadorContexto | None = None,
) -> dict:
    """Executa o pipeline completo sem tornar a API Gemini obrigatória."""
    parser = parser or ParserSimbolico()
    ast: RegraAST = parser.analisar(frase)
    contexto = recuperador.recuperar(frase) if recuperador else ""
    auditor_resultado = (auditor or AuditorLLM()).auditar(frase, ast, contexto)
    return {
        "Frase_Original": frase,
        "AST": ast.model_dump(mode="json"),
        "Contexto": contexto,
        "Avaliacao_LLM": auditor_resultado.model_dump(mode="json"),
    }


def recuperador_padrao() -> RecuperadorContexto:
    return RecuperadorContexto.de_jsonl(Path("dataset/contexto.jsonl"))
