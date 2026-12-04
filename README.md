# tsv-to-bi-multicloud

Pipeline local que transforma um TSV de vendas sintéticas em uma tabela analítica, em duas
implementações independentes que chegam aos mesmos números: Python puro e dbt sobre DuckDB.
No GCP, está implementada a [carga da camada raw](#gcp-carga-da-camada-raw).

```text
gerar_vendas_raw.py -> vendas_raw.tsv -+-> baseline.py                 (Python, stdlib)
                                       +-> stg_vendas -> fct_vendas    (dbt + DuckDB)
```

## Execução

Requer Python 3.13. O dbt Core 1.11 não inicia no 3.15 (`mashumaro UnserializableField`).

```powershell
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
pre-commit install
python data\gerar_vendas_raw.py
python pipelines\baseline.py
cd dbt_project
$env:PYTHONUTF8='1'
dbt build
```

O `dbt build` precisa rodar dentro de `dbt_project/`: o `profiles.yml` e o caminho do TSV são
relativos ao diretório atual.

## Gerador

`data/gerar_vendas_raw.py` grava `data/vendas_raw.tsv` (cerca de 37 MB, fora do git).

- **Reprodutível:** seed 42 em NumPy e Faker (`pt_BR`), e período fixo de 01/12/2024 a
  30/11/2025.
- **Volume:** 198.000 vendas e 2.000 duplicatas, com 5.000 clientes e 500 produtos.
- **Distribuições:** UF ponderada por população, preço log-uniforme por categoria (variação de
  ±10% por venda), pesos maiores em novembro, dezembro e na Black Friday.
- **Escrita:** UTF-8, tab, `\n`, `QUOTE_MINIMAL`. Aspas em nomes de produto são duplicadas.

A sujeira é aplicada nesta ordem:

1. `valor_unitario` vazio ou `NULL` (metade cada) em 3.960 vendas.
2. Dois espaços de cada lado em um campo de texto de 1.980 vendas.
3. Cópia de 2.000 vendas, inseridas em posições aleatórias.

Como a cópia vem por último, as duplicatas são idênticas às originais, inclusive na sujeira.

## Colunas

| Coluna | Tipo final | Observação |
|---|---|---|
| `id_venda` | texto | UUID, chave da deduplicação |
| `data_pedido` | timestamp | `AAAA-MM-DD HH:MM:SS` |
| `cliente_nome`, `cliente_email` | texto | |
| `cidade`, `uf` | texto | |
| `categoria`, `produto_nome` | texto | vírgulas, `&`, acentos e aspas |
| `quantidade` | inteiro | 1 a 10 |
| `valor_unitario` | decimal(18,2) | anulável |
| `status_pedido` | texto | Concluído, Cancelado, Pendente, Devolvido |
| `valor_total` | decimal(18,2) | derivada: `quantidade * valor_unitario` |

## Baseline em Python

`pipelines/baseline.py` usa só a biblioteca padrão e processa o arquivo em uma passada.

- Confere o cabeçalho e descarta linhas com número errado de colunas.
- Deduplica por `id_venda` antes de transformar, mantendo a primeira ocorrência.
- Faz `strip` em todos os campos; `''` e `NULL` em `valor_unitario` viram `None`.
- Usa `Decimal` para os valores monetários.
- Descarta e conta linhas com erro de parse; status desconhecido é contado, mas mantido.

Sai com código 1 se algum contador divergir do esperado. Os registros ficam em memória e só são
gravados com `--output CAMINHO`. `--input CAMINHO` troca o arquivo de entrada.

## dbt

```text
dbt_project/
  dbt_project.yml
  profiles.yml
  models/
    staging/   _sources.yml  _staging.yml  stg_vendas.sql
    marts/     _marts.yml    fct_vendas.sql
  tests/
    baseline/  contagens_iguais_ao_baseline.sql  receita_igual_ao_baseline.sql
  target/      gerado: artefatos e local.duckdb
  logs/        gerado
```

`dbt clean` apaga `target/` e `logs/`, inclusive o banco, que o próximo `dbt build` recria.

| Objeto | Materialização | O que faz |
|---|---|---|
| `raw.vendas_raw` | source externa | `read_csv` direto no TSV, com `all_varchar=true` |
| `stg_vendas` | view | `trim`, `''` e `NULL` para nulo em todas as colunas, `cast` |
| `fct_vendas` | table | `row_number()` por `id_venda` e `valor_total` |

O caminho de entrada é a var `raw_path`:

```powershell
dbt build --vars "{raw_path: '../data/outro.tsv'}"
```

Diferenças em relação ao baseline:

- Um valor que não converte interrompe o `dbt build`, em vez de ser descartado e contado.
- A deduplicação ordena por `data_pedido`. O resultado é o mesmo porque as cópias são idênticas.
- O `trim` do DuckDB remove espaços; o `strip` do Python remove qualquer espaço em branco.

## Testes

São 8 testes sobre `fct_vendas` e a source:

- `unique` e `not_null` em `id_venda`.
- `not_null` em `data_pedido`, `quantidade` e `status_pedido`.
- `accepted_values` em `status_pedido`.
- `contagens_iguais_ao_baseline` e `receita_igual_ao_baseline`.

Os dois últimos têm os números fixos no SQL:

| Métrica | Valor |
|---|---|
| Linhas lidas | 200.000 |
| Linhas finais | 198.000 |
| `valor_unitario` nulo | 3.960 |
| Linhas com espaços extras (por `id_venda`) | 1.980 |
| Receita Concluído | 404.080.771,16 |
| Receita Pendente | 68.138.591,44 |
| Receita Devolvido | 44.547.357,35 |
| Receita Cancelado | 44.539.446,19 |
| Receita Concluído em SP | 90.805.405,69 |

Ao mudar o gerador ou usar outro arquivo, atualize os testes e o `ESPERADO` do baseline.

## GCP: carga da camada raw

Terraform em `terraform/gcp/`: envia o TSV ao Cloud Storage e carrega a tabela
`raw.vendas_raw` no BigQuery. O dbt ainda roda somente no DuckDB.

```text
vendas_raw.tsv -> Cloud Storage -> load job -> BigQuery raw.vendas_raw
```

### Pré-requisitos (fora do Terraform)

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

### Execução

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

### Recursos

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

### Verificação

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

### Remoção

```powershell
terraform -chdir=terraform/gcp destroy -var project_id=SEU_PROJETO
```

Apaga bucket, datasets e dados, inclusive o que for criado dentro dos datasets. As APIs continuam
ativas. O ciclo de `destroy` e novo `apply` ainda não foi testado.

## Teste de desempenho local

Medição de 03/12/2026 com o arquivo padrão (200.000 linhas, cerca de 37 MB).

### Máquina

| Item | Valor |
|---|---|
| CPU | AMD Ryzen 7 5700X, 8 núcleos e 16 threads |
| RAM | 16 GB (2 x 8 GB a 2666 MT/s) |
| Disco | ADATA SU650, SSD SATA de 224 GB |
| Sistema | Windows 10 IoT Enterprise LTSC (10.0.19044) |
| Software | Python 3.13.17, dbt Core 1.12.8, dbt-duckdb 1.11.1, DuckDB 2.0.1 |

### Método

- **Baseline por etapa:** uma execução de aquecimento e 5 medidas no mesmo processo, com
  `time.perf_counter`.
- **Processo completo:** 5 execuções de cada pipeline, do início ao fim do comando.
- **dbt:** `dbt build` com 4 threads, sobre um banco já existente. Os tempos internos vêm de
  `target/run_results.json`.
- **Memória:** `tracemalloc`, em execução separada. Conta só alocações do Python.
- **`strptime`:** teste isolado com 198.000 conversões de uma mesma data, menor de 3 repetições.

Os valores são medianas, salvo indicação, com arquivos provavelmente já em cache. Os scripts de
medição não fazem parte do repositório.

### Baseline: 2,7 s

| Etapa | Tempo |
|---|---|
| Ler, deduplicar e transformar | 2,37 s |
| Somente ler o CSV (parte da etapa acima) | 0,38 s |
| Resumo das receitas | 0,11 s |
| Gravar o resultado (apenas com `--output`) | 0,84 s |

Pico de memória: 246 MB, porque todos os registros ficam em memória.

O maior custo isolado é a conversão da data: `datetime.strptime` levou 1,00 s no teste isolado,
contra 0,025 s de `datetime.fromisoformat`. O baseline continua usando `strptime`.

### dbt: 4,55 s

| Parte | Tempo |
|---|---|
| Execução de models e testes | 0,95 s |
| Restante: inicialização, leitura do projeto e encerramento | cerca de 3,6 s |

| Item mais lento | Tempo |
|---|---|
| `fct_vendas` | 0,45 s |
| `contagens_iguais_ao_baseline` (lê o TSV de novo) | 0,22 s |
| `stg_vendas` | 0,11 s |

Os itens rodam em paralelo, então seus tempos se sobrepõem. Os totais dos dois pipelines não são
diretamente comparáveis: o dbt também grava um banco e roda 8 testes.

## Qualidade de código

As verificações abaixo não cobrem os arquivos Terraform.

Regras: sem comentários nem docstrings, até 300 linhas por arquivo e 100 colunas por linha.

| Comando | O que faz |
|---|---|
| `python tools\formatar.py` | `ruff format` e `sqlfluff fix` |
| `python tools\lint.py` | todas as verificações, sem alterar arquivos |

| Verificação | Ferramenta |
|---|---|
| Estilo Python | `ruff` |
| Tamanho de arquivo Python | `pylint` |
| Estilo SQL | `sqlfluff` |
| Comentários e docstrings (Python, SQL, YAML) | `tools/check_no_comments.py` |
| Linhas e colunas (Python, SQL, YAML) | `tools/check_limites.py` |

- O pre-commit roda as mesmas verificações. Se um hook alterar arquivos, refaça o `git add`.
- `#!`, `# noqa`, `# type:` e `# pragma` são aceitos em Python.
- O sqlfluff usa o templater `jinja`. Cada macro `dbt.*` nova precisa de um substituto em
  `tools/sqlfluff_libs/dbt.py`.
