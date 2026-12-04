# GCP

O Terraform desta pasta envia o TSV ao Cloud Storage e carrega a tabela
`raw.vendas_raw` no BigQuery. O dbt cria `stg_vendas` e `fct_vendas` no dataset `vendas`.

```text
vendas_raw.tsv -> Cloud Storage -> load job -> raw.vendas_raw -> dbt -> vendas.fct_vendas
```

## Pré-requisitos (fora do Terraform)

O Terraform não cria projeto, organização, faturamento nem alerta. Cada pessoa usa os seus.

- Terraform 1.9 ou mais recente e Google Cloud SDK (testado com 1.17.2 e 594.0.1).
- Um projeto no Google Cloud, dentro de uma organização ou não.
- Faturamento ativo no projeto. **Crie um alerta de orçamento antes de aplicar**; o alerta avisa,
  mas não bloqueia gastos.
- O arquivo `data/vendas_raw.tsv` já gerado.
- Dois logins: o da CLI e o das credenciais que o Terraform usa.

```powershell
gcloud auth login
gcloud auth application-default login
```

## Execução

Na raiz do projeto, trocando `SEU_PROJETO` pelo ID do seu projeto:

```powershell
terraform -chdir=terraform/gcp init
terraform -chdir=terraform/gcp plan -var project_id=SEU_PROJETO
terraform -chdir=terraform/gcp apply -var project_id=SEU_PROJETO
```

| Variável | Padrão |
|---|---|
| `project_id` | sem padrão |
| `region` | `southamerica-east1` |
| `tsv_path` | `../../data/vendas_raw.tsv` |

## Recursos

| Recurso | O que cria |
|---|---|
| `google_project_service` | ativa as APIs do BigQuery e do Storage |
| `google_storage_bucket` | `<project_id>-vendas-entrada`, sem acesso público |
| `google_storage_bucket_object` | `vendas/vendas_raw.tsv` |
| `google_bigquery_dataset` | `raw` e `vendas` |
| `google_bigquery_table` | `raw.vendas_raw`, 11 colunas `STRING` |
| `random_id` | sufixo do nome do job |
| `google_bigquery_job` | carga do bucket para a tabela, com `WRITE_TRUNCATE` |

- **Nova carga:** acontece quando o conteúdo do TSV muda ou a tabela é recriada. O sufixo
  aleatório existe porque o BigQuery não aceita repetir o nome de um job.
- **Campos vazios:** a carga os grava como `NULL`. O texto `NULL`, os espaços e as duplicatas
  chegam como estão no arquivo.
- **Estado:** `terraform.tfstate` é local e fica fora do git.

## Verificação

No primeiro `apply` foram criados 9 recursos, e um `plan` em seguida não indicou mudanças.
Contagens iguais no BigQuery e no arquivo, antes da deduplicação:

| Contagem | Valor |
|---|---|
| Linhas | 200.000 |
| `id_venda` distintos | 198.000 |
| Linhas com espaços extras | 1.992 |
| `valor_unitario` com o texto `NULL` | 2.001 |
| `valor_unitario` vazio no arquivo, nulo na tabela | 1.991 |
| `status_pedido` Concluído | 143.855 |

## dbt no BigQuery

Depois do `apply`, com a `venv` ativada:

```powershell
$env:GCP_PROJECT_ID='SEU_PROJETO'
$env:PYTHONUTF8='1'
cd dbt_project
dbt build --target gcp
```

- O target `gcp` usa as credenciais padrão (`method: oauth`) e a região `southamerica-east1`,
  fixa em `profiles.yml`. O target padrão continua sendo `local`.
- A única diferença de SQL é a macro `tipo_decimal`: `decimal(18, 2)` no DuckDB e `numeric` no
  BigQuery, que não aceita precisão dentro do `cast`.
- Resultado: `PASS=10`, com contagens e receitas iguais às do baseline.

| Medida (3 execuções, mediana) | Valor |
|---|---|
| `dbt build --target gcp`, processo completo | 15,1 s |
| Execução de models e testes | 10,4 s |
| Dados cobrados por execução | 143 MiB |

Medido da máquina descrita no [teste local](../../README.md#máquina), contra `southamerica-east1`.

## Remoção

```powershell
terraform -chdir=terraform/gcp destroy -var project_id=SEU_PROJETO
```

Apaga bucket, datasets e dados, inclusive o que for criado dentro dos datasets. As APIs continuam
ativas. O ciclo de `destroy` e novo `apply` ainda não foi testado.
