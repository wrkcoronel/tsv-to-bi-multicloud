# GCP

O Terraform desta pasta cria a estrutura no BigQuery. Os arquivos vão direto do computador para a
tabela `raw.vendas_raw` com `bq load`, e o dbt cria `stg_vendas` e `fct_vendas` no dataset
`vendas`.

```text
TSV -> bq load -> raw.vendas_raw -> dbt -> vendas.fct_vendas
```

## Pré-requisitos (fora do Terraform)

O Terraform não cria projeto, organização, faturamento nem alerta. Cada pessoa usa os seus.

- Terraform 1.9 ou mais recente e Google Cloud SDK (testado com 1.17.2 e 594.0.1).
- Um projeto no Google Cloud, dentro de uma organização ou não.
- Faturamento ativo no projeto. **Crie um alerta de orçamento antes de aplicar**; o alerta avisa,
  mas não bloqueia gastos.
- O arquivo `data/vendas_raw.tsv` já gerado.
- Dois logins: o do `gcloud` e `bq`, e o usado pelo Terraform e pelo dbt.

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

## Recursos

| Recurso | O que cria |
|---|---|
| `google_project_service` | ativa a API do BigQuery |
| `google_bigquery_dataset` | `raw` e `vendas` |
| `google_bigquery_table` | `raw.vendas_raw`: 12 colunas `STRING` e `carregado_em`, partição diária |

O Terraform cuida só da estrutura: um `apply` não carrega nem apaga dados. O `terraform.tfstate`
é local e fica fora do git.

## Carga inicial

A tabela tem uma 13ª coluna, `carregado_em`, com padrão `CURRENT_TIMESTAMP()` e partição diária.
O `bq load` recebe o esquema das 12 colunas do TSV (`data\colunas.json`) para que o padrão seja
aplicado. `--replace` não serve aqui: ele trocaria o esquema e perderia a partição. Para
substituir o conteúdo, esvazie a tabela antes:

```powershell
bq --project_id=SEU_PROJETO query --use_legacy_sql=false "truncate table raw.vendas_raw"
bq --project_id=SEU_PROJETO --location=southamerica-east1 load --noreplace `
  --source_format=CSV --field_delimiter=tab --skip_leading_rows=1 `
  raw.vendas_raw data\vendas_raw.tsv data\colunas.json
```

- A carga grava campos vazios como `NULL`. O texto `NULL`, os espaços e as duplicatas chegam como
  estão no arquivo.
- Carga de 41 MB medida em 22,2 s (1 execução). Linhas, `id_venda` distintos, aspas, textos `NULL`
  e status Concluído conferem com o arquivo.

## dbt no BigQuery

Depois da carga inicial, com a `venv` ativada:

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
- Resultado com a carga inicial: `PASS=12`, com contagens e receitas iguais às do baseline.

Medido antes da coluna `enviado_em`:

| Medida (3 execuções, mediana) | Valor |
|---|---|
| `dbt build --target gcp`, processo completo | 15,1 s |
| Execução de models e testes | 10,4 s |
| Dados cobrados por execução | 143 MiB |

Medido da máquina descrita no
[teste local](../../docs/desempenho-local.md#máquina), contra `southamerica-east1`.

## Envio das novidades

Acrescenta linhas à tabela, com `--noreplace`:

```powershell
python data\gerar_novidades.py
bq --project_id=SEU_PROJETO --location=southamerica-east1 load --noreplace `
  --source_format=CSV --field_delimiter=tab --skip_leading_rows=1 `
  raw.vendas_raw data\vendas_novidades.tsv data\colunas.json
```

Depois, em `dbt_project/`:

```powershell
dbt build --target gcp --exclude tag:baseline
```

| Conferência | Valor |
|---|---|
| Linhas em `raw.vendas_raw` | 203.000 |
| Linhas em `vendas.fct_vendas` | 200.000 |
| Testes | `PASS=10` |
| Receita por status | igual à do [teste local](../../README.md#dados-que-mudam) |
| Tempo do `bq load` (621 KB, 1 execução) | 7,3 s |

Enviar o mesmo arquivo de novo duplica linhas na raw, mas não no `fct_vendas`. Com 39 MiB, o
`fct_vendas` foi cobrado em 44 MiB no `--full-refresh` e em 53 MiB num build incremental sem
dados novos: o filtro por `carregado_em` vem de outra consulta e não elimina partições, e o
`merge` lê a tabela de destino. `quarentena_vendas` (20 MiB) e os testes (90 MiB) leem a
`stg_vendas` inteira a cada build. O ganho do incremental aqui é escrever menos, não pagar menos.

## Por que sem Cloud Storage

A primeira versão passava o TSV por um bucket e carregava pela API de jobs. Para este caso, em que
quem produz o arquivo também dispara o envio, o `bq load` direto bastou. Em troca, não há cópia dos
arquivos originais na nuvem nem gatilho por chegada de arquivo. A versão com bucket está no
histórico do git.

## Benchmark: arquivo pequeno e grande

Medição de 03/12/2026, a partir da máquina do
[teste local](../../docs/desempenho-local.md#máquina), contra
`southamerica-east1`. O arquivo grande é gerado com `--escala 17`.

| Medida | 200 mil linhas (39 MiB) | 3,4 milhões (671 MiB) |
|---|---|---|
| `bq load --replace`, comando completo | 11,2 s | 39,5 s |
| `bq load`, job no BigQuery | 4,2 s | 9,1 s |
| `dbt build` no BigQuery, processo | 16,4 s | 16,7 s |
| `dbt build` no BigQuery, models e testes | 11,8 s | 12,1 s |
| Dados cobrados por `dbt build` | 177 MiB | 1.447 MiB |
| `dbt build` no DuckDB local, processo | 4,6 s | 13,0 s |
| `dbt build` no DuckDB local, models e testes | 0,95 s | 5,6 s |
| `baseline.py`, processo | 2,7 s | 52,4 s |
| `baseline.py`, pico de memória | 246 MB | 4,5 GB |

- Os tempos de `bq load` e `dbt build` são medianas de 3 execuções.
- No arquivo grande rodam 10 testes; os de números fixos ficam de fora. No pequeno, 12.
- No pequeno, os valores do DuckDB e do baseline vêm da medição local anterior, ainda sem
  `enviado_em`, e a memória foi medida de outra forma (`tracemalloc`, no grande o pico do processo).
- Os totais por status do arquivo grande são iguais no BigQuery e no DuckDB.
- O valor em reais não foi conferido no faturamento.

## Rede durante as cargas

O comando completo inclui o envio pela internet; o tempo do job vem das estatísticas do BigQuery
(`startTime` a `endTime`).

| Medida | 39 MiB | 671 MiB |
|---|---|---|
| Comando completo, menor e maior | 9,8 a 12,6 s | 32,9 a 48,2 s |
| Bytes enviados pela placa de rede | 40 MiB | 678 MiB |
| Fora do job: envio e partida do `bq`, mediana | 6,8 s | 28,1 s |

- Conexão por cabo, placa de 1 Gbps. A velocidade contratada não foi registrada.
- O envio total ficou cerca de 1% acima do tamanho do arquivo grande, sinal de que nada mais
  enviava um volume relevante. O contador da placa não separa por programa.
- Antes das cargas, 10 s ociosos: 0,04 Mbit/s de envio e 0,30 Mbit/s de recepção. Os programas do
  dia a dia estavam abertos.
- No arquivo grande, os 678 MiB em 28,1 s dão uma média de pelo menos 200 Mbit/s.
- A maior parte da variação entre execuções está fora do job. Para comparar clouds, use o tempo
  do job e meça o envio da mesma forma.

## Esforço

| Item | Valor |
|---|---|
| Terraform | 4 recursos |
| Diferença de SQL em relação ao DuckDB | 1 macro (`tipo_decimal`) |
| `destroy` | 2,7 s |
| `apply` do zero | 9,3 s |

## Remoção

```powershell
terraform -chdir=terraform/gcp destroy -var project_id=SEU_PROJETO
```

Apaga os datasets e todos os dados, inclusive as tabelas do dbt. A API continua ativa.

O ciclo foi testado: depois do `destroy`, um `apply`, a carga inicial e o `dbt build` voltaram a
passar nos 12 testes, com os mesmos números.
