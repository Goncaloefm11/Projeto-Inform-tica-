from pathlib import Path
from regras_negocio.models import ExemploCorpus


def carregar_corpus(caminho: str | Path) -> list[ExemploCorpus]:
    return [ExemploCorpus.model_validate_json(linha) for linha in Path(caminho).read_text(encoding="utf-8").splitlines() if linha.strip()]
