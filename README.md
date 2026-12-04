<div align="center">

# tsv-to-bi-multicloud

**O mesmo pipeline de TSV até o BI, implementado e medido no GCP, na AWS e na Azure.**

Um arquivo TSV, dados que mudam e nenhum servidor próprio: qual cloud resolve, e quanto custa trocar de uma para outra?

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-FF694B?style=flat-square&logo=dbt&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-844FBA?style=flat-square&logo=terraform&logoColor=white)
![Google Cloud](https://img.shields.io/badge/Google_Cloud-4285F4?style=flat-square&logo=googlecloud&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-232F3E?style=flat-square&logo=amazonwebservices&logoColor=white)
![Azure](https://img.shields.io/badge/Azure-0078D4?style=flat-square&logo=microsoftazure&logoColor=white)

[Conclusão](#conclusão) · [Como ficou em cada cloud](#como-ficou-em-cada-cloud) · [Ambiente local](#ambiente-local) · [Execução](#execução)

**Projeto pessoal · Engenharia de dados**

</div>

---

## O que é o projeto

O mesmo pipeline foi implementado no [GCP](terraform/gcp/README.md), na [AWS](terraform/aws/README.md)
e na [Azure](terraform/azure/README.md), com Terraform e dbt.

Em cada cloud foi usado o caminho mais simples, com custo zero ou quase zero, que recebe o arquivo
e roda o dbt. O objetivo é medir quanto o pipeline muda e o que custa trocar de cloud, não comparar
os motores entre si.

```text
TSV -> raw (acumula todos os envios) -> stg_vendas -> fct_vendas (versão mais recente)
```

## Conclusão

- **As três chegam aos mesmos totais**, com cerca de 200 mil e 3,4 milhões de linhas.
- **Para este caso, o GCP foi a opção mais adequada entre as configurações testadas:** recebe o
  arquivo direto do computador, tratou o volume maior mais rápido e roda em São Paulo.
- **AWS:** atende, mas o Athena exige o S3, e a conta usada só permitia Ohio.
- **Azure:** exigiu um carregador próprio, e o banco pequeno e gratuito ficou lento no volume maior.
  Isso não vale para outros serviços ou tamanhos da Azure.
- **Lock-in:** o SQL quase não mudou. O que prende é a infraestrutura e a forma de carregar.
- **Categorias diferentes:** o BigQuery é um warehouse, o Athena consulta arquivos no storage e o
  Azure SQL é um banco transacional. Os tempos refletem essa escolha, feita por custo, e não a
  cloud em si.

Os dados são sintéticos. Custo em reais, orquestração, autenticação de usuários e painel de BI
ficaram fora do escopo medido.

## Como ficou em cada cloud

| Medida | GCP | AWS | Azure |
|---|---|---|---|
| Serviço | BigQuery | S3 e Athena | Azure SQL, 2 vCores |
| Categoria | warehouse colunar | consulta em data lake | banco relacional |
| Cobrança | dados lidos | dados lidos | computação por vCore |
| Região | `southamerica-east1` | `us-east-2` | `brazilsouth` |
| Envio e carga, 39 MiB | 11,2 s | 4,7 s (só envio) | 15,4 s |
| Envio e carga, 671 MiB | 39,5 s | 22,4 s (só envio) | 186,1 s |
| `dbt build`, 39 MiB | 16,4 s | 32,4 s | 36,1 s |
| `dbt build`, 671 MiB | 16,7 s | 38,7 s | 274,5 s |
| Dados cobrados ou lidos, 671 MiB | 1.447 MiB | 1.483 MiB | cobrança por computação |
| `destroy` / `apply` | 2,7 s / 9,3 s | 12,3 s / 15,5 s | 52,0 s / 199,1 s |
| Entrada do arquivo | `bq load` | cópia para o S3 | script próprio |
| Mudanças nos models | 1 macro | nenhuma | nenhuma |

As três chegam aos mesmos totais. Ao comparar os tempos, considere:

- Os tempos medem a opção testada em cada cloud, não os motores.
- A AWS está em Ohio, a única região permitida na conta usada; o envio não é comparável.
- Na AWS não há carga: a leitura do arquivo acontece dentro do `dbt build`.
- A Azure foi medida em um banco de uso geral, pequeno e gratuito. O resultado vale para essa
  configuração. O equivalente ao BigQuery e ao Athena seria o Synapse serverless SQL pool, que
  também cobra pelos dados lidos, ou um warehouse do Fabric, cobrado por capacidade. Nenhum dos
  dois foi testado.
- Na Azure, as três execuções do `dbt build` no arquivo grande levaram 390, 265 e 275 s. A
  primeira mais lenta é compatível com o banco serverless saindo da pausa ou da capacidade mínima.
- No GCP, o `dbt build` levou quase o mesmo tempo com 39 e 671 MiB: com esse volume, o tempo
  medido é sobretudo latência fixa das consultas, e não capacidade de processamento.
- As medições são anteriores à quarentena, ao modelo incremental e a `carregado_em`.
- Cada medição foi feita em uma noite, de uma única máquina. Detalhes nos READMEs de cada cloud.
- A rede não foi registrada do mesmo modo. No GCP há medição ociosa antes das cargas e o tempo
  da cloud separado do envio; na AWS e na Azure há só os bytes enviados, sem medição ociosa nem
  separação. Durante a medição da Azure, houve comandos pequenos na AWS na mesma conexão.

## Ambiente local

Sem cloud, o pipeline roda em duas implementações independentes que chegam aos mesmos números:
Python puro e dbt sobre DuckDB. Os tempos estão no [teste local](docs/desempenho-local.md).

```text
gerar_vendas_raw.py -> vendas_raw.tsv -+-> baseline.py                 (Python, stdlib)
                                       +-> stg_vendas -> fct_vendas    (dbt + DuckDB)
```

## Execução

Testado com Python 3.13. No 3.15, o dbt Core 1.11 não iniciou (`mashumaro UnserializableField`);
a versão fixada hoje, 1.12.8, não foi testada nele.

`requirements.txt` cobre gerador, baseline e dbt com DuckDB; `requirements-dev.txt` acrescenta
lint e pre-commit, e `requirements-clouds.txt`, os adaptadores de GCP, AWS e Azure.

```powershell
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pre-commit install
python data\gerar_vendas_raw.py
python pipelines\baseline.py
cd dbt_project
$env:PYTHONUTF8='1'
dbt build
```

O `dbt build` roda dentro de `dbt_project/`: `profiles.yml` e TSV são relativos a essa pasta.

## Gerador

`data/gerar_vendas_raw.py` grava `data/vendas_raw.tsv` (cerca de 41 MB, fora do git).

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

## Dados que mudam

`data/gerar_novidades.py` lê a carga inicial e grava `data/vendas_novidades.tsv`, simulando um
segundo envio (seed 7):

- 1.000 vendas que estavam `Pendente` voltam como `Concluído`;
- 2.000 vendas novas;
- 5 vendas novas com valores que não convertem (`abc` e `dois`).

A versão mais recente é a da carga mais recente: `carregado_em`, registrado por quem recebe o
arquivo e não pelo relógio de quem envia, com desempate pelo nome do arquivo. `enviado_em`
continua no resultado só como informação. No DuckDB, `carregado_em` é a data de modificação do
arquivo, então gere as novidades depois da carga inicial.

O `fct_vendas` é incremental: a cada `dbt build`, processa só as linhas com `carregado_em` maior que
o último já incluído e substitui as vendas que já existiam. Ao trocar a carga inicial, use
`--full-refresh`.

```powershell
python data\gerar_novidades.py
cd dbt_project
dbt build --vars "{raw_path: '../data/vendas_*.tsv'}" --exclude tag:baseline
```

Os testes com a tag `baseline` conferem números fixos da carga inicial, por isso ficam de fora.
As 5 linhas inválidas vão para `quarentena_vendas`. Se a versão nova de uma venda que já existe
for recusada, o `fct_vendas` mantém a versão anterior; o motivo fica só na quarentena.

| Após as novidades | Antes | Depois |
|---|---|---|
| Linhas em `fct_vendas` | 198.000 | 200.000 |
| Receita Concluído | 404.080.771,16 | 411.244.944,78 |
| Receita Pendente | 68.138.591,44 | 65.909.662,44 |

Vendas apagadas na origem não são detectadas. O baseline não combina versões.

Para um arquivo maior, `--escala N` grava `N` blocos de 200 mil linhas em
`data/escala/vendas_raw.tsv`. O primeiro bloco é idêntico ao arquivo padrão, e os testes com a tag
`baseline` não valem para essa escala. As listas de UFs, categorias e marcas ficam em
`data/catalogo.py`.

```powershell
python data\gerar_vendas_raw.py --escala 17
cd dbt_project
dbt build --vars "{raw_path: '../data/escala/vendas_raw.tsv'}" --exclude tag:baseline
```

## Colunas

As 12 colunas do TSV ficam só em `data/colunas.json`, lido pelo gerador, pelo baseline,
pelo carregador da Azure, pelo Terraform do GCP e da AWS e pelo `bq load`. As duas últimas
colunas abaixo são acrescentadas na carga.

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
| `enviado_em` | timestamp | momento do envio, informado por quem envia |
| `arquivo_origem` | texto | arquivo de onde veio a linha; nulo no BigQuery |
| `carregado_em` | timestamp | momento da carga no destino, define a versão mais recente |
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
  macros/      tipo_decimal.sql  conversao_segura.sql  colunas_ingestao.sql
  models/
    staging/   _sources.yml  _staging.yml  stg_vendas.sql
    marts/     _marts.yml    fct_vendas.sql  quarentena_vendas.sql
  tests/
    baseline/  contagens_iguais_ao_baseline.sql  receita_igual_ao_baseline.sql
    versao/    fct_tem_a_versao_mais_recente.sql  sem_empate_entre_versoes.sql
    qualidade/ rejeicao_dentro_do_limite.sql
  target/      gerado: artefatos e local.duckdb
  logs/        gerado
```

`dbt clean` apaga `target/` e `logs/`, inclusive o banco, que o próximo `dbt build` recria.

| Objeto | Materialização | O que faz |
|---|---|---|
| `raw.vendas_raw` | source externa | `read_csv` no TSV, com o nome e a data do arquivo |
| `stg_vendas` | view | `trim`, nulos, conversão segura e `motivo_rejeicao` |
| `quarentena_vendas` | table | linhas que não converteram, com motivo e valor |
| `fct_vendas` | incremental | versão mais recente das linhas válidas e `valor_total` |

As macros isolam as diferenças entre os motores: `conversao_segura` (`try_cast` ou `safe_cast`),
`tipo_decimal` e `colunas_ingestao` (de onde vêm `arquivo_origem` e `carregado_em`).

O caminho de entrada é a var `raw_path`:

```powershell
dbt build --vars "{raw_path: '../data/outro.tsv'}"
```

Diferenças em relação ao baseline:

- Um valor que não converte vai para a quarentena; o baseline descarta e conta.
- A deduplicação mantém a carga mais recente; o baseline, a primeira ocorrência. Na carga
  inicial o resultado é o mesmo, porque as cópias são idênticas.
- O `trim` do DuckDB remove espaços; o `strip` do Python remove qualquer espaço em branco.

## Testes

São 13 testes:

- `unique` e `not_null` em `id_venda`.
- `not_null` em `data_pedido`, `quantidade`, `status_pedido`, `enviado_em` e `carregado_em`.
- `accepted_values` em `status_pedido`.
- `fct_tem_a_versao_mais_recente`: cada venda tem a carga mais recente.
- `sem_empate_entre_versoes`: falha se uma venda tiver versões diferentes na mesma carga e no mesmo
  arquivo (compara status, quantidade, valor e `enviado_em`).
- `rejeicao_dentro_do_limite`: falha se, em alguma carga (`carregado_em` e `arquivo_origem`),
  mais de 5 por mil das linhas forem para a quarentena (var `limite_rejeicao_por_mil`). O segundo
  envio de teste tem 1,7 por mil.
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

## Qualidade de código

Regras: sem comentários nem docstrings, até 300 linhas por arquivo e 100 colunas por linha.
As explicações ficam nos READMEs, não no código. O [CI](.github/workflows/ci.yml) roda o lint, o
baseline, o dbt no DuckDB (carga inicial, novidades e quarentena) e o `fmt` e o `validate` do
Terraform a cada PR.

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
  `tools/sqlfluff_libs/dbt.py`, e cada macro do projeto, um em `.sqlfluff`.

## Licença

[MIT](LICENSE).
