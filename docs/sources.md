# Fontes do MVP

## Objetivo

Este documento registra as fontes escolhidas para o MVP, os motivos da escolha, os principais trade-offs e a ordem recomendada de ingestao.

## Principios de selecao

- priorizar fontes oficiais e publicas;
- evitar dependencias com contrato fragil para o MVP;
- combinar baixa complexidade inicial com valor analitico real;
- introduzir heterogeneidade de granularidade de forma gradual.

## Fontes selecionadas

### 1. Banco Central - SGS

Tipo de dado:
Series temporais macroeconomicas.

Papel no MVP:
Fornecer um dataset oficial, simples e de baixo volume para validar a primeira ingestao `bronze`.

Recorte inicial recomendado:
- serie `432` para taxa Selic;
- expansao futura para outras series apenas depois da primeira carga estabilizada.

Vantagens:
- API oficial;
- resposta simples em JSON;
- baixa complexidade de parsing;
- boa fonte para validar contratos e rastreabilidade.

Trade-offs:
- menor riqueza estrutural que outras fontes;
- valor analitico depende de combinacao com outras camadas de mercado.

### 2. Banco Central - PTAX

Tipo de dado:
Cotacoes cambiais com granularidade intradiaria.

Papel no MVP:
Introduzir um dado oficial com mais variabilidade temporal e necessidade real de consolidacao na camada `silver`.

Recorte inicial recomendado:
- moeda `USD`;
- janela historica limitada no primeiro ciclo.

Vantagens:
- API oficial;
- dado de mercado util para analise;
- ajuda a demonstrar tratamento de granularidade.

Trade-offs:
- pode retornar varias cotacoes por dia;
- exige definicao clara do que sera mantido em `bronze` e agregado em `silver`.

### 3. CVM - Cadastro de Fundos

Tipo de dado:
Dados cadastrais de fundos de investimento.

Papel no MVP:
Servir como dimensao principal para enriquecer o dado diario de fundos.

Arquivo inicial recomendado:
- `cad_fi.csv`

Vantagens:
- fonte oficial;
- modelo de negocio aderente ao mercado financeiro brasileiro;
- bom ponto de apoio para joins com fatos diarios.

Trade-offs:
- volume maior que BCB;
- schema pode ter mais colunas do que o necessario no primeiro ciclo.

### 4. CVM - Informe Diario de Fundos

Tipo de dado:
Dados diarios operacionais e patrimoniais de fundos.

Papel no MVP:
Fornecer o fato diario principal para a primeira camada `gold`.

Arquivo inicial recomendado:
- `inf_diario_fi_YYYYMM.zip`

Vantagens:
- fonte oficial e relevante para analise;
- conecta dado cadastral com comportamento diario;
- cria um caso de uso de negocio mais forte para portfolio.

Trade-offs:
- volume consideravelmente maior;
- distribuicao por arquivos mensais comprimidos;
- exige mais cuidado com recorte temporal e performance inicial.

## Fontes nao selecionadas para o primeiro ciclo

### yfinance

Motivo para nao ser a fonte principal:
Apesar da praticidade, nao e uma fonte oficial do mercado brasileiro e traz um contrato menos robusto para discutir governanca, estabilidade e confiabilidade em contexto de portfolio de Engenharia de Dados.

### B3 COTAHIST

Motivo para adiar:
E uma fonte interessante para a fase 2, mas adiciona parsing mais trabalhoso e mais complexidade antes de validarmos o fluxo principal do MVP.

## Ordem recomendada de ingestao

1. `BCB SGS`
2. `BCB PTAX`
3. `CVM cadastro de fundos`
4. `CVM informe diario de fundos`

## Produto analitico esperado

A combinacao dessas fontes deve permitir a construcao de uma primeira visao `gold` capaz de relacionar o comportamento de fundos e variaveis macroeconomicas, mantendo uma narrativa forte para portfolio e entrevistas.
