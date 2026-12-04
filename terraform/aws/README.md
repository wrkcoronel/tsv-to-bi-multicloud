# AWS

O Terraform desta pasta cria o bucket, o catálogo no Glue e o workgroup do Athena. O TSV é enviado
ao S3, o Athena lê o arquivo direto de lá e o dbt cria `stg_vendas` e `fct_vendas`.

```text
TSV -> S3 -> tabela externa raw.vendas_raw -> dbt (Athena) -> vendas.fct_vendas
```

Diferente do GCP, o bucket é necessário: o Athena consulta os arquivos que estão no S3.

## Pré-requisitos

- Conta na AWS com faturamento ativo e um alerta de orçamento.
- AWS CLI 2 e `aws login`.
- Testado em `us-east-2`, a única região permitida na conta usada.

O Terraform e o dbt foram executados com as credenciais temporárias no ambiente do terminal:

```powershell
aws configure export-credentials --format powershell | Invoke-Expression
```

## Execução

```powershell
terraform -chdir=terraform/aws init
terraform -chdir=terraform/aws apply
$env:AWS_BUCKET = terraform -chdir=terraform/aws output -raw bucket
aws s3 cp data\vendas_raw.tsv s3://$env:AWS_BUCKET/raw/vendas_raw/vendas_raw.tsv
$env:PYTHONUTF8='1'
cd dbt_project
dbt build --target aws --target-path target/aws --log-path logs/aws
```

Para as novidades, envie um segundo arquivo ao mesmo prefixo e deixe de fora os testes fixos:

```powershell
aws s3 cp data\vendas_novidades.tsv s3://$env:AWS_BUCKET/raw/vendas_raw/vendas_novidades.tsv
cd dbt_project
dbt build --target aws --target-path target/aws --log-path logs/aws --exclude tag:baseline
```

`arquivo_origem` e `carregado_em` vêm de `"$path"` e `"$file_modified_time"`, colunas do
próprio Athena. Como o Athena não as aceita dentro de uma view, `stg_vendas` é tabela nesta
cloud. O `fct_vendas` é Iceberg, porque o `merge` incremental exige esse formato; uma
`fct_vendas` criada por versão anterior precisa ser apagada antes do primeiro build.

A tabela raw é **o conteúdo do prefixo** `raw/vendas_raw/`. Para substituir os dados, remova os
arquivos de lá antes de enviar os novos.

## Recursos

| Recurso | Uso |
|---|---|
| `aws_s3_bucket` e bloqueio de acesso público | entrada, dados do dbt e resultados |
| `aws_glue_catalog_database` | `raw` e `vendas` |
| `aws_glue_catalog_table` | tabela externa com `OpenCSVSerde`, 12 colunas `string` |
| `aws_athena_workgroup` | limite de 2 GiB lidos por consulta |

## Verificado

- `apply`: 7 recursos.
- Raw igual ao arquivo: 200.000 linhas, aspas, espaços, textos `NULL` e vazios (vazio chega como
  texto vazio).
- `PASS=12` na carga inicial e `PASS=10` após as novidades, com os mesmos totais do local.
- Nenhuma mudança nos models foi necessária.

## Medições

Medição de 04/12/2026, a partir da máquina do
[teste local](../../docs/desempenho-local.md#máquina), contra
`us-east-2`. Medianas de 3 execuções.

| Medida | 39 MiB | 671 MiB |
|---|---|---|
| Envio ao S3 (`aws s3 cp`) | 4,7 s | 22,4 s |
| `dbt build`, processo | 32,4 s | 38,7 s |
| `dbt build`, models e testes | 28,1 s | 34,0 s |
| Dados lidos por `dbt build` | 168 MiB | 1.483 MiB |

- Não há etapa de carga: o arquivo é lido quando o dbt consulta.
- No arquivo grande, os totais por status são iguais aos das outras implementações.
- `destroy` em 12,3 s e `apply` em 15,5 s (1 execução); depois, os testes voltaram a passar. O
  banco `default` do Glue é criado pela AWS e permanece.
