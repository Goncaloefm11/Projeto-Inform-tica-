# Linguagem Natural Controlada para Regras Corporativas

Especificação de um fragmento de Português Controlado, do tipo MOCL (_Machine-Oriented Controlled Language_), para escrever regras corporativas de forma não ambígua e convertê-las numa Árvore de Sintaxe Abstrata (AST).

Projeto desenvolvido no âmbito do Mestrado em Engenharia Informática da Universidade do Minho, sob orientação do Professor Hugo Daniel Macedo.

**Autores:** Gonçalo Magalhães (PG61524) e Eduarda Pereira (PG61516)

## Sobre o Projeto

Escrever regras organizacionais em linguagem natural livre gera ambiguidades difíceis de processar automaticamente. Delegar a tradução para código a LLMs introduz não-determinismo e risco de alucinações. Este projeto propõe um fragmento controlado do português, com vocabulário e gramática restritos, aplicado a dois domínios:

1. **Domínio I — Controlo de Acessos:** permissões, proibições e obrigações (ex.: _"O utilizador não pode alterar dados se a sessão tiver expirado."_).
2. **Domínio II — Auditoria Transacional no retalho:** regras reativas, consultas analíticas e diretivas de visualização (ex.: _"O sistema lista as transações no último mês."_).

## Abordagem

O projeto separa explicitamente dois mundos:

- **Mundo determinístico — a especificação formal.** A linguagem é definida por uma gramática livre de contexto em notação EBNF (Secção 6.2 e Apêndice A do relatório). Esta gramática é o contrato formal da linguagem e a base para a geração futura de um _parser_ determinístico.
- **Mundo não determinístico — o protótipo exploratório.** O ficheiro [`parser.py`](parser.py) usa o _spaCy_ (`pt_core_news_sm`) para analisar a frase, extrair sujeito, operador deôntico, ação, recurso, condição e contexto, normalizar sinónimos (ex.: `apagar`/`remover` → `ELIMINAR`) e emitir alertas interativos (pronomes ambíguos, ações destrutivas, envios sem destinatário). A AST resultante é encaminhada para um _visitor_ de cada domínio (`visitor_controlo_acesso` ou `visitor_auditoria`).

Por se basear num modelo estatístico, o protótipo não oferece garantias formais. Serve para explorar a extração e a deteção de ambiguidades, e não como compilador final.

## Como Executar

**Pré-requisitos:** Python 3.10 ou superior.

```bash
python -m venv venv
source venv/bin/activate
pip install spacy
python -m spacy download pt_core_news_sm
python parser.py
```

O script analisa as frases, definidas na lista `frases` no final de `parser.py`:

- as seis frases de exemplo da Secção 6.4.2 do relatório (Exemplos 1 a 6);
- as 64 frases do corpus (32 do Domínio I, Secção 5.1, e 32 do Domínio II, Secção 5.2);
- as 12 frases inválidas da Tabela 1 (seis por domínio).

Para cada frase, imprime a AST em JSON, os alertas gerados (pronomes ambíguos, ações destrutivas, envios sem destinatário) e a saída do _visitor_ do domínio correspondente. A saída dos seis primeiros exemplos coincide com os Exemplos 1 a 6 do relatório.

## Trabalho Futuro

- Gerar um _parser_ determinístico com ANTLR a partir da gramática EBNF.
- Implementar os _visitors_ de execução (políticas de acesso em JSON/YAML e consultas SQL).