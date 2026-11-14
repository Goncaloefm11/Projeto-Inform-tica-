from __future__ import annotations
from enum import Enum
from typing import Any
from pydantic import BaseModel, ConfigDict, Field

class Modalidade(str, Enum):
    PERMISSAO = "PERMISSÃO"
    PROIBICAO = "PROIBIÇÃO"
    OBRIGACAO = "OBRIGAÇÃO"
    DESCONHECIDA = "DESCONHECIDA"


class RegraAST(BaseModel):
    """Representação estável da semântica mínima de uma regra."""

    model_config = ConfigDict(extra="forbid")

    sujeito: str | None = None
    modalidade: Modalidade = Modalidade.DESCONHECIDA
    flags: list[str] = Field(default_factory=list)
    acao: str | None = None
    recurso: str | None = None
    restricao: str | None = None
    condicao: str | None = None
    contexto_temporal: str | None = None
    entidades: dict[str, list[str]] = Field(default_factory=dict)
    alertas: list[str] = Field(default_factory=list)


class AuditoriaResultado(BaseModel):
    """Saída validada de uma auditoria humana ou LLM."""

    model_config = ConfigDict(extra="forbid")

    status: str = Field(pattern=r"^(OK|NOK|AVISO|ERRO)$")
    confianca: int = Field(ge=0, le=100)
    motivo: str
    categorias: list[str] = Field(default_factory=list)
    restricoes_extraidas: list[str] = Field(default_factory=list)


class AutoVocabulario(BaseModel):
    """Vocabulário proposto pelo LLM, sujeito a revisão humana."""

    perfis: list[str] = Field(default_factory=list)
    recursos: list[str] = Field(default_factory=list)
    acoes: list[str] = Field(default_factory=list)
    modalidades: list[str] = Field(default_factory=list)
    termos_ambiguos: list[str] = Field(default_factory=list)


class ExemploCorpus(BaseModel):
    id: str
    texto: str
    anotacao: RegraAST
    auditor_humano: str | None = Field(default=None, pattern=r"^(OK|NOK)$")
    fonte: str = "corpus_inicial"
    notas: str | None = None


class DocumentoContexto(BaseModel):
    id: str
    titulo: str
    texto: str
    etiquetas: list[str] = Field(default_factory=list)


def ast_para_dict(ast: RegraAST | dict[str, Any]) -> dict[str, Any]:
    """Normaliza objetos Pydantic e dicionários para prompts/relatórios."""
    return ast.model_dump(mode="json") if isinstance(ast, RegraAST) else ast
