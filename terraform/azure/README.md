# Azure

O Terraform desta pasta cria o grupo de recursos, o servidor e o banco Azure SQL. O TSV é carregado
direto do computador por `pipelines/carregar_azure.py`, e o dbt cria `stg_vendas` e `fct_vendas`.

```text
TSV -> carregar_azure.py (bulk copy) -> raw.vendas_raw -> dbt -> vendas.fct_vendas
```

## Pré-requisitos

- Assinatura do Azure e um alerta de orçamento.
- Azure CLI no `PATH` e `az login`.

## Execução

```powershell
$env:ARM_SUBSCRIPTION_ID = az account show --query id -o tsv
$env:TF_VAR_meu_ip = Invoke-RestMethod https://api.ipify.org
terraform -chdir=terraform/azure init
terraform -chdir=terraform/azure apply
$env:AZURE_SQL_SERVER = terraform -chdir=terraform/azure output -raw servidor
python pipelines\carregar_azure.py data\vendas_raw.tsv --substituir
$env:PYTHONUTF8='1'
cd dbt_project
dbt build --target azure --target-path target/azure --log-path logs/azure
```

Para as novidades, carregue sem `--substituir`:

```powershell
python pipelines\carregar_azure.py data\vendas_novidades.tsv
cd dbt_project
dbt build --target azure --target-path target/azure --log-path logs/azure --exclude tag:baseline
```

## Recursos

| Recurso | Uso |
|---|---|
| `azurerm_resource_group` | agrupa tudo, em `brazilsouth` |
| `azurerm_mssql_server` | somente autenticação Entra ID, sem senha |
| `azapi_resource` | banco serverless de 2 vCores na oferta gratuita |
| `azurerm_mssql_firewall_rule` | libera um único IP |

O banco usa `useFreeLimit` com `AutoPause`: ao esgotar a cota gratuita ele pausa, em vez de cobrar.
Esse atributo não existe no `azurerm`, por isso o banco é criado pelo `azapi`.

## Particularidades

- O schema `raw` e a tabela são criados pelo carregador, não pelo Terraform.
- O cabeçalho do arquivo precisa ser igual a `data/colunas.json`, e a tabela existente, ter as
  mesmas colunas; senão a carga para sem mexer em nada.
- A carga vai primeiro para `raw.vendas_raw_carga`, pelo `bulkcopy` do driver `mssql-python`, e só
  depois, numa transação, substitui ou é acrescentada à tabela raw. Se cair no meio, a raw fica
  como estava.
- `arquivo_origem` é o nome do arquivo, e `carregado_em` tem padrão `sysutcdatetime()` no servidor.
- O texto continua em `nvarchar`. Em teste, uma coluna `varchar` com collation UTF-8 deixou de
  bater com o literal `'Concluído'`, o que quebraria os testes de status e receita.
- O dbt usa `authentication: ActiveDirectoryDefault`, e o `fct_vendas` incremental usa
  `delete+insert`.

## Verificado

- `apply`: 5 recursos.
- Raw igual ao arquivo: 200.000 linhas, aspas, espaços, textos `NULL` e vazios.
- `PASS=12` na carga inicial e `PASS=10` após as novidades, com os mesmos totais do local.
- Nenhuma mudança nos models foi necessária.

## Medições

Medição de 04/12/2026, a partir da máquina do
[teste local](../../docs/desempenho-local.md#máquina), contra
`brazilsouth`, com 2 vCores serverless na oferta gratuita.

| Medida | 39 MiB | 671 MiB |
|---|---|---|
| `carregar_azure.py`, processo | 15,4 s (mediana de 3) | 186,1 s (1 execução) |
| `dbt build`, processo (mediana de 3) | 36,1 s | 274,5 s |
| `dbt build`, models e testes (mediana de 3) | 29,7 s | 271,0 s |
| Bytes enviados pela placa de rede | 80 MiB | 1.360 MiB |

- No arquivo grande, as três execuções do `dbt build` levaram 390, 265 e 275 s.
- O envio é cerca do dobro do arquivo, compatível com o texto em `nvarchar` (2 bytes por caractere).
- Após o arquivo grande, o banco ocupava 1.654 MB.
- Os totais por status são iguais aos das outras implementações.
- `destroy` em 52,0 s e `apply` em 199,1 s (1 execução); depois, os testes voltaram a passar.
