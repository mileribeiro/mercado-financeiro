# Backlog Priorizado

## Principios de priorizacao

- entregar valor ponta a ponta o quanto antes;
- reduzir risco arquitetural primeiro;
- adiar complexidade que nao melhora o MVP.

## Backlog

### P0

1. Implementar a ingestao `bronze` do cadastro de fundos da CVM.
2. Implementar a ingestao `bronze` do informe diario de fundos da CVM.
3. Avaliar metricas derivadas para a primeira camada `gold`.

## Entregas concluidas

- `2026-07-14`: ingestao `bronze` inicial de `BCB SGS` implementada com escrita em `Parquet`, validacoes minimas e teste de transformacao.
- `2026-07-14`: ingestao `bronze` inicial de `BCB PTAX` implementada com escrita em `Parquet`, preservando a granularidade intradiaria e cobrindo transformacao, validacao e escrita.
- `2026-07-14`: primeira transformacao `silver` do `BCB PTAX` implementada com consolidacao diaria usando a regra `Fechamento > ultima cotacao do dia`.
- `2026-07-14`: padronizacao `silver` da serie `BCB SGS` implementada para disponibilizar a `Selic` diaria pronta para integracao analitica.
- `2026-07-14`: primeira tabela `gold` implementada com `PTAX` como base e `left join` da `Selic`, preservando datas de mercado e expondo cobertura por flags.

### P1

1. Adicionar configuracao por variaveis de ambiente.
2. Estruturar logging e tratamento de erros.
3. Criar testes para transformacoes centrais.
4. Documentar fluxos operacionais e convencoes do projeto.
5. Avaliar selecao de recorte temporal do MVP para controlar volume inicial da CVM.

### P2

1. Empacotar a execucao com Docker se isso simplificar a reprodutibilidade.
2. Avaliar uso de DuckDB para consultas e validacoes locais.
3. Planejar a primeira evolucao para AWS.

## Fora do escopo inicial

Os itens abaixo nao entram no MVP por enquanto:

- Kafka;
- Airflow;
- Spark distribuido;
- streaming em tempo real;
- multiplos consumidores analiticos em paralelo;
- B3 COTAHIST como primeira fonte de mercado;
- `yfinance` como fonte principal do MVP.
