# Arquitetura Inicial

## Objetivo da arquitetura

A arquitetura inicial foi desenhada para entregar um pipeline ponta a ponta simples, rastreavel e facil de evoluir. O foco neste momento e validar o fluxo de dados e a organizacao do projeto antes de introduzir componentes distribuidos ou servicos gerenciados mais complexos.

## Problema que a plataforma resolve

A plataforma deve consolidar dados financeiros de fontes heterogeneas, preservando o dado bruto, aplicando padronizacao progressiva e disponibilizando dados confiaveis para analise.

## Visao em camadas

```text
Fontes externas
    |
    v
Ingestao
    |
    v
Bronze -> Silver -> Gold
    |
    v
Consumo analitico
```

## Responsabilidade de cada camada

### Bronze

Armazena os dados o mais proximos possivel da origem, com minima interferencia. Esta camada prioriza rastreabilidade, reprocessamento e auditoria.

### Silver

Aplica padronizacao estrutural e de qualidade, incluindo normalizacao de colunas, conversao de tipos, tratamento de nulos e deduplicacao quando fizer sentido.

### Gold

Disponibiliza tabelas orientadas ao consumo analitico, modeladas para responder perguntas de negocio especificas.

## Decisoes tecnicas iniciais

### Python como base do MVP

Python oferece boa produtividade para ingestao, transformacao e testes sem adicionar complexidade operacional desnecessaria nesta etapa.

### Formato colunar como padrao de persistencia analitica

O formato `Parquet` e um bom candidato para o MVP por combinar eficiencia de armazenamento, leitura seletiva de colunas e compatibilidade futura com motores como Spark, DuckDB e Athena.

### Arquitetura local-first

O projeto sera estruturado para executar localmente primeiro. Isso acelera iteracao, reduz custo e permite evoluir para AWS com mais seguranca depois que os contratos de dados e o fluxo principal estiverem estaveis.

### Sem Spark, Kafka ou orquestrador no inicio

Essas tecnologias sao uteis em cenarios especificos, mas introduzi-las agora aumentaria o custo cognitivo e operacional antes de validar o problema central.

## Fluxo esperado do MVP

1. Extrair dados de fontes publicas definidas para o MVP.
2. Salvar os dados brutos em `bronze` com informacoes de rastreabilidade.
3. Aplicar transformacoes para gerar datasets padronizados em `silver`.
4. Produzir ao menos um dataset `gold` orientado a uma pergunta analitica real.
5. Disponibilizar documentacao suficiente para explicar as decisoes em portfolio e entrevistas.

## Riscos identificados

- Escopo excessivo logo no inicio.
- Escolha de fontes com acesso instavel ou schema imprevisivel.
- Complexidade desnecessaria de infraestrutura para um MVP ainda nao validado.
- Falta de definicao clara sobre o produto analitico da camada `gold`.

## Direcao de evolucao

Quando o fluxo local estiver estavel, a evolucao natural da arquitetura pode incluir:

- armazenamento em nuvem;
- catalogacao e consultas serverless;
- processamento distribuido;
- orquestracao de pipelines;
- monitoramento e observabilidade mais robustos.
