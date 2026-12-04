locals {
  colunas = [for c in jsondecode(file("${path.module}/../../data/colunas.json")) : c.name]
}

resource "google_project_service" "apis" {
  for_each = toset(["bigquery.googleapis.com"])

  service            = each.value
  disable_on_destroy = false
}

resource "google_bigquery_dataset" "dataset" {
  for_each = toset(["raw", "vendas"])

  dataset_id                 = each.value
  location                   = var.region
  delete_contents_on_destroy = true

  depends_on = [google_project_service.apis]
}

resource "google_bigquery_table" "vendas_raw" {
  dataset_id          = google_bigquery_dataset.dataset["raw"].dataset_id
  table_id            = "vendas_raw"
  deletion_protection = false
  schema = jsonencode(concat(
    [for coluna in local.colunas : { name = coluna, type = "STRING", mode = "NULLABLE" }],
    [{
      name                   = "carregado_em"
      type                   = "TIMESTAMP"
      mode                   = "NULLABLE"
      defaultValueExpression = "CURRENT_TIMESTAMP()"
    }],
  ))

  time_partitioning {
    type  = "DAY"
    field = "carregado_em"
  }
}
