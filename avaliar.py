import json
from pathlib import Path
from avaliacao.metricas import avaliar_ast, avaliar_auditoria
from dataset.io import carregar_corpus
from regras_negocio.auditor_llm.auditor import AuditorLLM
from regras_negocio.contexto import RecuperadorContexto
from regras_negocio.parser_simbolico.parser import ParserSimbolico

def main() -> None:
    corpus = carregar_corpus(Path("dataset/corpus.jsonl"))
    parser = ParserSimbolico()
    predicoes = [parser.analisar(item.texto) for item in corpus]
    print(json.dumps({"ast": avaliar_ast(predicoes, [item.anotacao for item in corpus])}, ensure_ascii=False, indent=2))
    auditor = AuditorLLM()
    contexto = RecuperadorContexto.de_jsonl(Path("dataset/contexto.jsonl"))
    resultados = [auditor.auditar(item.texto, pred, contexto.recuperar(item.texto))
                  for item, pred in zip(corpus, predicoes)]
    ouro = [item.auditor_humano for item in corpus if item.auditor_humano]
    print(json.dumps({"auditoria": avaliar_auditoria(resultados, ouro)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
