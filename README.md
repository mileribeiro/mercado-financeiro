# Plataforma de Dados do Mercado Financeiro

## Objetivo

Este repositório documenta e implementa uma plataforma de dados voltada para o mercado financeiro, com foco em demonstrar fundamentos de Engenharia de Dados aplicados a um problema de negócio plausível.

O objetivo do projeto nao e apenas usar ferramentas da stack moderna, mas construir uma arquitetura coerente, evolutiva e justificavel em contexto de portfolio profissional.

## Problema de negocio

Empresas consomem dados financeiros vindos de fontes diferentes, com formatos, frequencias, qualidade e mecanismos de acesso distintos. Isso dificulta a consolidacao, a padronizacao e o consumo analitico confiavel.

Este projeto simula a construcao de uma plataforma responsavel por:

- coletar dados de multiplas fontes;
- armazenar os dados brutos com rastreabilidade;
- padronizar e tratar os dados em camadas;
- disponibilizar conjuntos confiaveis para consumo analitico.

## Escopo do MVP

O MVP prioriza um fluxo ponta a ponta simples e funcional:

- ingestao de poucas fontes publicas e gratuitas;
- armazenamento em camadas `bronze`, `silver` e `gold`;
- persistencia em formato colunar;
- transformacoes iniciais em Python;
- documentacao arquitetural e backlog evolutivo.

Tecnologias mais complexas, como Spark, Kafka e orquestradores, serao adicionadas apenas quando houver justificativa tecnica clara.

## Estrutura inicial

```text
.
|-- README.md
|-- data/
|   |-- bronze/
|   |-- silver/
|   `-- gold/
|-- docs/
|   |-- adr/
|   |   `-- 0001-mvp-architecture.md
|   |-- contracts/
|   |-- architecture.md
|   |-- backlog.md
|   `-- sources.md
|-- requirements.txt
|-- src/
|   `-- mercado_financeiro/
|       |-- config.py
|       |-- ingestion/
|       `-- storage/
`-- tests/
```

## Documentacao

- Visao de arquitetura: [docs/architecture.md](/Users/milena/Repositories/mercado_financeiro/docs/architecture.md)
- Catalogo de fontes do MVP: [docs/sources.md](/Users/milena/Repositories/mercado_financeiro/docs/sources.md)
- Backlog priorizado: [docs/backlog.md](/Users/milena/Repositories/mercado_financeiro/docs/backlog.md)
- Decisao arquitetural inicial: [docs/adr/0001-mvp-architecture.md](/Users/milena/Repositories/mercado_financeiro/docs/adr/0001-mvp-architecture.md)
- Contratos minimos de `bronze`:
- [BCB SGS](/Users/milena/Repositories/mercado_financeiro/docs/contracts/bronze/bcb_sgs_series.md)
- [BCB PTAX](/Users/milena/Repositories/mercado_financeiro/docs/contracts/bronze/bcb_ptax_quotes.md)
- [CVM cadastro de fundos](/Users/milena/Repositories/mercado_financeiro/docs/contracts/bronze/cvm_funds_registry.md)
- [CVM informe diario de fundos](/Users/milena/Repositories/mercado_financeiro/docs/contracts/bronze/cvm_funds_daily.md)

## Primeira ingestao implementada

A primeira entrega executavel do projeto e a ingestao `bronze` da serie `432` do `BCB SGS`, com escrita em `Parquet` e metadados de rastreabilidade.

### Preparacao do ambiente

```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
```

### Executar a ingestao BCB SGS

```bash
PYTHONPATH=src ./.venv/bin/python -m mercado_financeiro.ingestion.bcb_sgs \
  --start-date 2026-07-01 \
  --end-date 2026-07-13
```

Saida esperada:
- arquivo `Parquet` em `data/bronze/bcb_sgs/series_432/extracted_YYYY-MM-DD/`;
- contrato alinhado ao documento [docs/contracts/bronze/bcb_sgs_series.md](/Users/milena/Repositories/mercado_financeiro/docs/contracts/bronze/bcb_sgs_series.md).

### Executar a ingestao BCB PTAX

```bash
PYTHONPATH=src ./.venv/bin/python -m mercado_financeiro.ingestion.bcb_ptax \
  --start-date 2026-07-01 \
  --end-date 2026-07-03 \
  --currency-code USD
```

Saida esperada:
- arquivo `Parquet` em `data/bronze/bcb_ptax/currency_USD/extracted_YYYY-MM-DD/`;
- contrato alinhado ao documento [docs/contracts/bronze/bcb_ptax_quotes.md](/Users/milena/Repositories/mercado_financeiro/docs/contracts/bronze/bcb_ptax_quotes.md).

### Executar a transformacao silver diaria do BCB PTAX

```bash
PYTHONPATH=src ./.venv/bin/python -m mercado_financeiro.silver.bcb_ptax_daily \
  --bronze-path data/bronze/bcb_ptax/currency_USD/extracted_2026-07-15/bcb_ptax_USD_2026-07-01_2026-07-03.parquet
```

Saida esperada:
- arquivo `Parquet` em `data/silver/bcb_ptax_daily/currency_USD/transformed_YYYY-MM-DD/`;
- uma linha por `currency_code` e `quote_date`;
- regra de selecao `Fechamento > ultima cotacao do dia`.

### Executar a transformacao silver diaria do BCB SGS

```bash
PYTHONPATH=src ./.venv/bin/python -m mercado_financeiro.silver.bcb_sgs_daily \
  --bronze-path data/bronze/bcb_sgs/series_432/extracted_2026-07-15/bcb_sgs_432_2026-07-01_2026-07-13.parquet
```

Saida esperada:
- arquivo `Parquet` em `data/silver/bcb_sgs_daily/series_432/transformed_YYYY-MM-DD/`;
- uma linha por `series_id` e `reference_date`;
- dataset pronto para cruzamento futuro com o `PTAX` diario.

### Executar a primeira tabela gold

```bash
PYTHONPATH=src ./.venv/bin/python -m mercado_financeiro.gold.macro_market_daily \
  --ptax-silver-path data/silver/bcb_ptax_daily/currency_USD/transformed_2026-07-15/bcb_ptax_daily_USD.parquet \
  --sgs-silver-path data/silver/bcb_sgs_daily/series_432/transformed_2026-07-15/bcb_sgs_daily_432.parquet
```

Saida esperada:
- arquivo `Parquet` em `data/gold/macro_market_daily/currency_USD/series_432/transformed_YYYY-MM-DD/`;
- uma linha por `reference_date` do `PTAX`;
- `left join` com a `Selic`, preservando datas de mercado e expondo lacunas em `has_selic`.

### Executar os testes

```bash
PYTHONPATH=src ./.venv/bin/python -m unittest discover -s tests
```

## Principios desta primeira iteracao

- clareza acima de sofisticacao;
- MVP antes de distribuicao e orquestracao;
- tecnologias escolhidas para resolver problemas concretos;
- documentacao e justificativas como parte do produto.

## Proximos passos

1. Evoluir a analise da camada `gold` com metricas derivadas apenas quando houver justificativa clara.
2. Implementar a ingestao `bronze` do cadastro de fundos da CVM.
3. Implementar a ingestao `bronze` do informe diario de fundos da CVM.
