# Contrato Minimo - Bronze BCB SGS

## Objetivo

Registrar o contrato minimo da ingestao `bronze` para series temporais do Sistema Gerenciador de Series Temporais do Banco Central.

## Granularidade

Uma linha por `series_id` e `reference_date`.

## Chave minima

- `series_id`
- `reference_date`

## Campos obrigatorios

| Campo | Tipo logico | Descricao |
|---|---|---|
| `source_name` | string | Nome padronizado da fonte, por exemplo `bcb_sgs`. |
| `series_id` | string | Identificador da serie na origem. |
| `series_name` | string | Nome amigavel da serie configurado no projeto. |
| `reference_date` | date | Data de referencia do valor. |
| `value` | decimal | Valor numerico da serie. |
| `source_url` | string | Endpoint utilizado na extracao. |
| `extracted_at` | timestamp | Momento em que a extracao foi realizada. |
| `extraction_start_date` | date | Data inicial solicitada na extracao. |
| `extraction_end_date` | date | Data final solicitada na extracao. |

## Regras minimas de qualidade

- `series_id` nao pode ser nulo.
- `reference_date` deve ser convertivel para data.
- `value` deve ser convertivel para decimal.
- nao deve haver duplicidade para a chave `series_id + reference_date`.
- `source_url` e `extracted_at` devem estar sempre preenchidos.

## Observacoes de modelagem

- O nome da serie deve ser controlado pelo projeto para evitar dependencia de metadados externos no primeiro ciclo.
- A camada `bronze` preserva a granularidade original da resposta da API.
