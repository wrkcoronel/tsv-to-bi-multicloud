output "servidor" {
  value = azurerm_mssql_server.vendas.fully_qualified_domain_name
}

output "banco" {
  value = azapi_resource.banco.name
}
