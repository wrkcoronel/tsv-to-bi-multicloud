data "azurerm_client_config" "atual" {}

resource "random_id" "sufixo" {
  byte_length = 4
}

resource "azurerm_resource_group" "vendas" {
  name     = "tsv-bi-multicloud-rg"
  location = var.region
}

resource "azurerm_mssql_server" "vendas" {
  name                = "tsv-bi-${random_id.sufixo.hex}"
  resource_group_name = azurerm_resource_group.vendas.name
  location            = azurerm_resource_group.vendas.location
  version             = "12.0"
  minimum_tls_version = "1.2"

  azuread_administrator {
    login_username              = var.admin_login
    object_id                   = data.azurerm_client_config.atual.object_id
    tenant_id                   = data.azurerm_client_config.atual.tenant_id
    azuread_authentication_only = true
  }
}

resource "azapi_resource" "banco" {
  type      = "Microsoft.Sql/servers/databases@2023-08-01-preview"
  name      = "vendas"
  parent_id = azurerm_mssql_server.vendas.id
  location  = azurerm_resource_group.vendas.location

  body = {
    sku = {
      name     = "GP_S_Gen5"
      tier     = "GeneralPurpose"
      family   = "Gen5"
      capacity = 2
    }
    properties = {
      useFreeLimit                     = true
      freeLimitExhaustionBehavior      = "AutoPause"
      autoPauseDelay                   = 60
      minCapacity                      = 0.5
      maxSizeBytes                     = 34359738368
      requestedBackupStorageRedundancy = "Local"
    }
  }
}

resource "azurerm_mssql_firewall_rule" "minha_maquina" {
  name             = "minha-maquina"
  server_id        = azurerm_mssql_server.vendas.id
  start_ip_address = var.meu_ip
  end_ip_address   = var.meu_ip
}
