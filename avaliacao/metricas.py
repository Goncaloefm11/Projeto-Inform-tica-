"""Métricas reprodutíveis para a avaliação do projeto."""

from __future__ import annotations

from collections import Counter
from typing import Sequence

from regras_negocio.models import AuditoriaResultado, RegraAST


def _campos() -> tuple[str, ...]:
    return ("sujeito", "modalidade", "acao", "recurso", "restricao", "condicao", "contexto_temporal")


def avaliar_ast(predicoes: Sequence[RegraAST], ouro: Sequence[RegraAST]) -> dict[str, float]:
    if len(predicoes) != len(ouro) or not ouro:
        raise ValueError("predições e gold standard devem ter o mesmo tamanho não nulo")
    resultados = {}
    for campo in _campos():
        tp = sum(getattr(p, campo) == getattr(g, campo) and getattr(g, campo) is not None for p, g in zip(predicoes, ouro))
        fp = sum(getattr(p, campo) is not None and getattr(p, campo) != getattr(g, campo) for p, g in zip(predicoes, ouro))
        fn = sum(getattr(g, campo) is not None and getattr(p, campo) != getattr(g, campo) for p, g in zip(predicoes, ouro))
        precisao = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        resultados[f"{campo}_precision"] = precisao
        resultados[f"{campo}_recall"] = recall
        resultados[f"{campo}_f1"] = 2 * precisao * recall / (precisao + recall) if precisao + recall else 0.0
    valores = [getattr(p, c) == getattr(g, c) for p, g in zip(predicoes, ouro) for c in _campos()]
    resultados["accuracy_global"] = sum(valores) / len(valores)
    return resultados


def cohens_kappa(predicoes: Sequence[str], ouro: Sequence[str]) -> float:
    if len(predicoes) != len(ouro) or not ouro:
        raise ValueError("rótulos devem ter o mesmo tamanho não nulo")
    po = sum(p == o for p, o in zip(predicoes, ouro)) / len(ouro)
    categorias = set(predicoes) | set(ouro)
    pe = sum((predicoes.count(c) / len(ouro)) * (ouro.count(c) / len(ouro)) for c in categorias)
    return (po - pe) / (1 - pe) if pe != 1 else 1.0


def avaliar_auditoria(predicoes: Sequence[AuditoriaResultado], ouro: Sequence[str]) -> dict[str, float]:
    rotulos = [p.status for p in predicoes]
    acuracia = sum(p == o for p, o in zip(rotulos, ouro)) / len(ouro) if ouro else 0.0
    return {"accuracy": acuracia, "cohens_kappa": cohens_kappa(rotulos, list(ouro))}
