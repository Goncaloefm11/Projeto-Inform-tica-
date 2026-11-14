# Guia do projeto

## 1. Objetivo

O projeto analisa regras de negócio escritas em Português Controlado. O parser simbólico identifica âncoras simples e o Gemini 3.5 Flash Lite avalia a validade semântica, as restrições e o contexto da regra.

Fluxo conceptual:

```text
Texto
  -> parser simbólico
  -> sujeito + verbo + recurso + flag de modalidade
  -> contexto do domínio
  -> Gemini
  -> resposta Pydantic OK/NOK
  -> métricas e auditoria humana
```

## 2. Mapa de ficheiros

### Configuração

| Ficheiro | Função |
|---|---|
| [requirements.txt](requirements.txt) | Dependências Python do projeto. |
| [pyproject.toml](pyproject.toml) | Metadados do pacote, versão de Python e configuração do pytest. |
| [.gitignore](.gitignore) | Impede versionar `.env`, cache e bytecode. |
| `.env` | Guarda localmente `GEMINI_API_KEY`. |

### Execução

| Ficheiro | Função |
|---|---|
| [parserTest.py](parserTest.py) | Demonstração rápida de quatro regras, com AST, contexto e auditoria Gemini. |
| [avaliar.py](avaliar.py) | Executa o corpus positivo e calcula métricas da AST e da auditoria. |
| [gerar_vocabulario.py](gerar_vocabulario.py) | Usa o Gemini para propor perfis, recursos, ações e termos ambíguos a partir de um `.txt`. |

### Pacote principal

| Ficheiro | Função |
|---|---|
| [regras_negocio/models.py](regras_negocio/models.py) | Modelos Pydantic: AST, resultado da auditoria, corpus, contexto e vocabulário. |
| [regras_negocio/pipeline.py](regras_negocio/pipeline.py) | Orquestra parser, recuperação de contexto e auditoria. |
| [regras_negocio/contexto.py](regras_negocio/contexto.py) | Recupera documentos relevantes por correspondência lexical. |
| [regras_negocio/parser_simbolico/parser.py](regras_negocio/parser_simbolico/parser.py) | Deteta sujeito, verbo, modalidade, recurso, condições, restrições e alertas. |
| [regras_negocio/auditor_llm/auditor.py](regras_negocio/auditor_llm/auditor.py) | Envia a frase e as âncoras ao Gemini com resposta JSON estruturada. |
| [regras_negocio/__init__.py](regras_negocio/__init__.py) | Expõe os componentes principais do pacote. |

### Dados

| Ficheiro | Função |
|---|---|
| [dataset/corpus.jsonl](dataset/corpus.jsonl) | Corpus inicial de regras válidas com anotação gold. |
| [dataset/corpus_negativo.jsonl](dataset/corpus_negativo.jsonl) | Regras inválidas ou ambíguas para testar rejeição. |
| [dataset/contexto.jsonl](dataset/contexto.jsonl) | Glossário/documentos usados como contexto do domínio. |
| [dataset/regras_exemplo.txt](dataset/regras_exemplo.txt) | Entrada de exemplo para gerar vocabulário. |
| [dataset/vocabulario_oficial.json](dataset/vocabulario_oficial.json) | Vocabulário aprovado ou em revisão humana. |
| [dataset/io.py](dataset/io.py) | Carrega exemplos JSONL para modelos Pydantic. |

### Avaliação e testes

| Ficheiro | Função |
|---|---|
| [avaliacao/metricas.py](avaliacao/metricas.py) | Calcula Precision, Recall, F1, Accuracy e Cohen’s Kappa. |
| [avaliacao/__init__.py](avaliacao/__init__.py) | Expõe as funções de avaliação. |
| [tests/test_parser.py](tests/test_parser.py) | Testa extração, flags, ambiguidades e restrições. |
| [tests/test_metricas.py](tests/test_metricas.py) | Testa Cohen’s Kappa. |

## 3. Preparação inicial

Executar uma vez:

```bash
python -m venv venv
source venv/bin/activate
./venv/bin/python -m pip install -r requirements.txt
./venv/bin/python -m spacy download pt_core_news_sm
```

Confirmar que o `.env` contém:

```text
GEMINI_API_KEY=chave_local
```

O valor da chave nunca deve ser colocado em código, commits, relatórios ou
saídas de terminal.

## 4. Ordem recomendada de execução

### Passo 1 — Testar o projeto sem consumir Gemini

```bash
./venv/bin/pytest
```

Este comando valida o comportamento determinístico do parser e das métricas.

### Passo 2 — Experimentar o parser e a auditoria

```bash
./venv/bin/python parserTest.py
```

Este comando usa o modelo Gemini configurado e pode consumir quota da API.
Apresenta:

- frase original;
- AST;
- contexto recuperado;
- decisão Gemini;
- confiança;
- motivo;
- alertas.

### Passo 3 — Avaliar o corpus positivo

```bash
./venv/bin/python avaliar.py
```

Calcula Precision, Recall, F1 e Accuracy da AST. Também compara as decisões
do Gemini com o rótulo `auditor_humano`.

### Passo 4 — Gerar vocabulário candidato

```bash
./venv/bin/python gerar_vocabulario.py \
  dataset/regras_exemplo.txt \
  dataset/vocabulario_proposto.json
```

O resultado é apenas uma proposta. O investigador deve rever, corrigir e
promover manualmente os termos para o vocabulário oficial.

Também é possível escolher outro modelo:

```bash
./venv/bin/python gerar_vocabulario.py \
  dataset/regras_exemplo.txt \
  dataset/vocabulario_proposto.json \
  --modelo gemini-3.5-flash-lite
```

## 5. Tipos de flags

### 5.1 Flags de modalidade na AST

Representam o valor deôntico da regra:

| Texto | Flag | Significado |
|---|---|---|
| `pode` | `PERMISSÃO` | A ação é permitida. |
| `não pode` | `PROIBIÇÃO` | A ação é proibida. |
| `deve` | `OBRIGAÇÃO` | A ação é obrigatória. |
| `tem de` | `OBRIGAÇÃO` | A ação é obrigatória. |
| ausência de marcador | `DESCONHECIDA` | A modalidade não foi determinada. |

Exemplo:

```json
{
  "modalidade": "PROIBIÇÃO",
  "flags": ["PROIBIÇÃO"]
}
```

### 5.2 Estados da auditoria Gemini

| Estado | Significado |
|---|---|
| `OK` | Regra semanticamente aceitável. |
| `NOK` | Regra inválida, ambígua, vaga ou incompatível com o domínio. |
| `AVISO` | Auditoria não executada, normalmente por falta de chave API. |
| `ERRO` | Falha de comunicação ou resposta inválida do Gemini. |

### 5.3 Alertas do parser

Os alertas não são flags de modalidade. São problemas de qualidade:

- `Sujeito não identificado.`
- `Sujeito indeterminado ou ambíguo; requer validação humana.`
- `Modalidade deôntica não identificada.`
- `Ação não identificada.`
- `Aviso: Regra de acesso excessivamente genérica. Faltam restrições temporais ou de escopo.`

Uma regra com alertas de sujeito indeterminado ou de excesso de generalidade
não deve ser aceite automaticamente como `OK`.

### 5.4 Flags da linha de comandos

Atualmente existe uma opção de linha de comandos:

| Opção | Ficheiro | Função |
|---|---|---|
| `--modelo` | [gerar_vocabulario.py](gerar_vocabulario.py) | Escolhe o modelo Gemini. Por defeito: `gemini-3.5-flash-lite`. |

Exemplo:

```bash
./venv/bin/python gerar_vocabulario.py entrada.txt saida.json \
  --modelo gemini-3.5-flash-lite
```

`parserTest.py` e `avaliar.py` não têm flags de terminal neste momento; as
frases e os caminhos estão definidos no código.

## 6. Ordem para correr o projeto

1. Atualizar o corpus positivo e negativo.
2. Rever as anotações com especialistas.
3. Executar `pytest`.
4. Executar o parser sem Gemini e guardar as AST.
5. Gerar ou atualizar o vocabulário candidato.
6. Fazer revisão humana do vocabulário.
7. Executar auditoria Gemini com contexto.
8. Guardar respostas, modelo, data, prompt e métricas.
9. Comparar versões do parser, prompts e vocabulário.
10. Reportar resultados por domínio, tipo de regra e tipo de falha.
