output "bucket" {
  value = google_storage_bucket.entrada.name
}

output "tabela_raw" {
  value = "${var.project_id}.${google_bigquery_table.vendas_raw.dataset_id}.vendas_raw"
}
