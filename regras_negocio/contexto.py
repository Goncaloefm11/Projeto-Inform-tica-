from __future__ import annotations
import re
from pathlib import Path
from .models import DocumentoContexto

class RecuperadorContexto:
    def __init__(self, documentos: list[DocumentoContexto]):
        self.documentos = documentos

    @classmethod
    def de_jsonl(cls, caminho: str | Path) -> "RecuperadorContexto":
        import json
        docs = [DocumentoContexto.model_validate_json(linha) for linha in Path(caminho).read_text(encoding="utf-8").splitlines() if linha.strip()]
        return cls(docs)

    def recuperar(self, consulta: str, limite: int = 3) -> str:
        termos = set(re.findall(r"[a-záàâãéêíóôõúç0-9]+", consulta.lower()))
        pontuados = []
        for doc in self.documentos:
            corpus = f"{doc.titulo} {doc.texto} {' '.join(doc.etiquetas)}".lower()
            pontuados.append((len(termos & set(re.findall(r"[a-záàâãéêíóôõúç0-9]+", corpus))), doc))
        return "\n\n".join(f"[{doc.id}] {doc.titulo}: {doc.texto}" for pontos, doc in sorted(pontuados, key=lambda x: x[0], reverse=True)[:limite] if pontos > 0)
