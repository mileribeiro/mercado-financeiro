# Contrato Minimo - Bronze BCB PTAX

## Objetivo

Registrar o contrato minimo da ingestao `bronze` para cotacoes cambiais PTAX do Banco Central.

## Granularidade

Uma linha por cotacao retornada pela API, mantendo o nivel intradiario.

## Chave minima

- `currency_code`
- `quote_timestamp`
- `bulletin_type`

## Campos obrigatorios

| Campo | Tipo logico | Descricao |
|---|---|---|
| `source_name` | string | Nome padronizado da fonte, por exemplo `bcb_ptax`. |
| `currency_code` | string | Codigo da moeda consultada, por exemplo `USD`. |
| `quote_timestamp` | timestamp | Data e hora da cotacao retornada pela origem. |
| `quote_date` | date | Data derivada de `quote_timestamp` para apoio analitico. |
| `quote_buy` | decimal | Cotacao de compra. |
| `quote_sell` | decimal | Cotacao de venda. |
| `bulletin_type` | string | Tipo do boletim, por exemplo `Abertura` ou `Intermediario`. |
| `parity_buy` | decimal | Paridade de compra. |
| `parity_sell` | decimal | Paridade de venda. |
| `source_url` | string | Endpoint utilizado na extracao. |
| `extracted_at` | timestamp | Momento em que a extracao foi realizada. |

## Regras minimas de qualidade

- `currency_code` nao pode ser nulo.
- `quote_timestamp` deve ser convertivel para timestamp.
- `quote_buy` e `quote_sell` devem ser convertiveis para decimal.
- nao deve haver duplicidade para a chave `currency_code + quote_timestamp + bulletin_type`.
- `source_url` e `extracted_at` devem estar sempre preenchidos.

## Observacoes de modelagem

- A camada `bronze` deve manter as multiplas cotacoes intradiarias sem agregacao.
- A consolidacao diaria, se necessaria, deve acontecer apenas na `silver`.
