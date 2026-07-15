# Contrato Minimo - Bronze CVM Informe Diario de Fundos

## Objetivo

Registrar o contrato minimo da ingestao `bronze` para o informe diario de fundos da CVM.

## Granularidade

Uma linha por `fund_cnpj` e `reference_date`.

## Chave minima

- `fund_cnpj`
- `reference_date`

## Campos obrigatorios

| Campo | Tipo logico | Descricao |
|---|---|---|
| `source_name` | string | Nome padronizado da fonte, por exemplo `cvm_funds_daily`. |
| `fund_cnpj` | string | CNPJ do fundo. |
| `reference_date` | date | Data de referencia do informe diario. |
| `quota_value` | decimal | Valor da cota no dia. |
| `net_worth` | decimal | Patrimonio liquido. |
| `subscriptions_amount` | decimal | Valor de captacoes no dia. |
| `redemptions_amount` | decimal | Valor de resgates no dia. |
| `shareholder_count` | integer | Quantidade de cotistas. |
| `source_file` | string | Nome do arquivo mensal de origem. |
| `extracted_at` | timestamp | Momento em que a extracao foi realizada. |

## Regras minimas de qualidade

- `fund_cnpj` nao pode ser nulo.
- `reference_date` deve ser convertivel para data.
- campos numericos devem ser convertiveis para tipos numericos adequados.
- nao deve haver duplicidade para a chave `fund_cnpj + reference_date`.
- `source_file` e `extracted_at` devem estar sempre preenchidos.

## Observacoes de modelagem

- O recorte temporal inicial deve ser controlado para evitar volume desnecessario no primeiro ciclo.
- Campos analiticos derivados, como `aum`, nao devem nascer em `bronze`; quando fizer sentido, devem ser definidos em `silver` ou `gold` com regra explicitada.
- A camada `gold` podera combinar este fato diario com cadastro de fundos e series do Banco Central.
