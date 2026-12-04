locals {
  colunas = [
    "id_venda",
    "data_pedido",
    "cliente_nome",
    "cliente_email",
    "cidade",
    "uf",
    "categoria",
    "produto_nome",
    "quantidade",
    "valor_unitario",
    "status_pedido",
  ]
  tsv = "${path.module}/${var.tsv_path}"
}

resource "google_project_service" "apis" {
  for_each = toset(["bigquery.googleapis.com", "storage.googleapis.com"])

  service            = each.value
  disable_on_destroy = false
}

resource "google_storage_bucket" "entrada" {
  name                        = "${var.project_id}-vendas-entrada"
  location                    = var.region
  force_destroy               = true
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  depends_on = [google_project_service.apis]
}

resource "google_storage_bucket_object" "vendas" {
  name   = "vendas/vendas_raw.tsv"
  bucket = google_storage_bucket.entrada.name
  source = local.tsv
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
  schema = jsonencode([
    for coluna in local.colunas : { name = coluna, type = "STRING", mode = "NULLABLE" }
  ])
}

resource "random_id" "carga" {
  byte_length = 4

  keepers = {
    arquivo = filemd5(local.tsv)
    tabela  = google_bigquery_table.vendas_raw.creation_time
  }
}

resource "google_bigquery_job" "carga" {
  job_id   = "carga_vendas_${random_id.carga.hex}"
  location = var.region

  load {
    source_uris = [
      "gs://${google_storage_bucket.entrada.name}/${google_storage_bucket_object.vendas.name}",
    ]

    destination_table {
      project_id = var.project_id
      dataset_id = google_bigquery_table.vendas_raw.dataset_id
      table_id   = google_bigquery_table.vendas_raw.table_id
    }

    source_format     = "CSV"
    field_delimiter   = "\t"
    quote             = "\""
    skip_leading_rows = 1
    encoding          = "UTF-8"
    autodetect        = false
    write_disposition = "WRITE_TRUNCATE"
  }
}
