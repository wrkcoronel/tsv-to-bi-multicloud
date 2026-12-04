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
- A carga usa o `bulkcopy` do driver `mssql-python`, lendo o TSV com o módulo `csv`.
- O dbt usa `authentication: ActiveDirectoryDefault`.

## Verificado

- `apply`: 5 recursos.
- Raw igual ao arquivo: 200.000 linhas, aspas, espaços, textos `NULL` e vazios.
- `PASS=12` na carga inicial e `PASS=10` após as novidades, com os mesmos totais do local.
- Nenhuma mudança nos models foi necessária.

Ainda não foram medidos o arquivo grande, os tempos repetidos nem o ciclo de `destroy` e `apply`.
