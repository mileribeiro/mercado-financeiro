# Contrato Minimo - Bronze CVM Cadastro de Fundos

## Objetivo

Registrar o contrato minimo da ingestao `bronze` para o cadastro de fundos da CVM.

## Granularidade

Uma linha por fundo na visao cadastral ingerida.

## Chave minima

- `fund_cnpj`

## Campos obrigatorios

| Campo | Tipo logico | Descricao |
|---|---|---|
| `source_name` | string | Nome padronizado da fonte, por exemplo `cvm_funds_registry`. |
| `fund_cnpj` | string | CNPJ do fundo. |
| `fund_name` | string | Nome do fundo. |
| `administrator_name` | string | Nome do administrador. |
| `manager_name` | string | Nome do gestor. |
| `fund_status` | string | Situacao cadastral principal do fundo. |
| `fund_type` | string | Tipo ou classificacao principal do fundo. |
| `fund_start_date` | date | Data de inicio do fundo, quando disponivel. |
| `source_file` | string | Nome do arquivo de origem utilizado na carga. |
| `extracted_at` | timestamp | Momento em que a extracao foi realizada. |

## Regras minimas de qualidade

- `fund_cnpj` nao pode ser nulo.
- `source_file` e `extracted_at` devem estar sempre preenchidos.
- o contrato deve explicitar quais colunas da origem alimentam cada campo padronizado.
- duplicidades por `fund_cnpj` devem ser tratadas de forma explicita na etapa de ingestao.

## Observacoes de modelagem

- O arquivo original possui mais colunas do que o MVP precisa.
- O contrato minimo privilegia campos suficientes para identificacao, enriquecimento e futura analise.
