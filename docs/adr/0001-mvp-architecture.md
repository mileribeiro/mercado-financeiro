# ADR 0001 - Arquitetura inicial do MVP

## Status

Aceito

## Contexto

O projeto precisa demonstrar capacidade de estruturar uma plataforma de dados coerente para o mercado financeiro, mas ainda esta em fase inicial. Nao ha beneficio claro em comecar com componentes distribuidos, infraestrutura extensa ou muitas dependencias operacionais.

Ao mesmo tempo, o repositorio precisa nascer com organizacao suficiente para sustentar iteracoes pequenas, documentadas e justificadas.

## Decisao

Adotar uma arquitetura inicial orientada a MVP com as seguintes caracteristicas:

- execucao local como primeira forma de desenvolvimento;
- pipeline em camadas `bronze`, `silver` e `gold`;
- Python como linguagem principal do primeiro ciclo;
- persistencia analitica em formato colunar, com preferencia por `Parquet`;
- documentacao arquitetural e backlog tratados como artefatos centrais do projeto.

## Consequencias positivas

- menor complexidade operacional no inicio;
- iteracao mais rapida;
- foco no problema de negocio e nos contratos de dados;
- base mais facil de explicar em portfolio e entrevistas;
- menor risco de overengineering.

## Trade-offs

- o MVP nao exercita ainda ferramentas distribuidas da stack;
- algumas decisoes de escala ficarao adiadas para fases futuras;
- a execucao local nao substitui validacoes futuras em ambiente cloud.

## Alternativas consideradas

### Comecar com Spark

Foi descartado neste momento porque o volume e a complexidade do MVP ainda nao justificam o aumento de setup, dependencia e custo cognitivo.

### Comecar com Kafka

Foi descartado porque o caso inicial nao requer processamento orientado a eventos nem streaming em tempo real.

### Comecar diretamente em AWS

Foi adiado para evitar que a infraestrutura domine a fase em que ainda estamos definindo fontes, contratos e modelagem das camadas.
