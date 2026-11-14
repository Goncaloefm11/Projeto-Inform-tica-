"""Propõe um vocabulário a partir de regras; a aprovação continua humana.
Uso:
    python gerar_vocabulario.py regras.txt dataset/vocabulario_proposto.json
"""
from __future__ import annotations
import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from regras_negocio.models import AutoVocabulario


def gerar(caminho_entrada: Path, caminho_saida: Path, modelo: str = "gemini-3.5-flash-lite") -> None:
    load_dotenv()
    if not caminho_entrada.is_file():
        raise FileNotFoundError(
            f"Ficheiro de regras não encontrado: {caminho_entrada}. "
            "Indica o caminho de um ficheiro .txt existente."
        )
    chave = os.getenv("GEMINI_API_KEY")
    if not chave:
        raise RuntimeError("GEMINI_API_KEY não está configurada.")
    regras = caminho_entrada.read_text(encoding="utf-8")
    cliente = genai.Client(api_key=chave)
    resposta = cliente.models.generate_content(
        model=modelo,
        contents=(
            "Extrai um vocabulário candidato das regras seguintes. Classifica apenas termos "
            "explicitamente presentes em perfis, recursos, ações e modalidades. Marca termos "
            "ambíguos. A saída será revista por um humano; não acrescentes explicações.\n\n" + regras
        ),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=AutoVocabulario,
        ),
    )
    vocabulario = (
        AutoVocabulario.model_validate(resposta.parsed)
        if getattr(resposta, "parsed", None)
        else AutoVocabulario.model_validate_json(resposta.text)
    )
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    caminho_saida.write_text(vocabulario.model_dump_json(indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("entrada", type=Path)
    parser.add_argument("saida", type=Path)
    parser.add_argument("--modelo", default="gemini-3.5-flash-lite")
    args = parser.parse_args()
    gerar(args.entrada, args.saida, args.modelo)
