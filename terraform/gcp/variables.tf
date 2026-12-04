variable "project_id" {
  type        = string
  description = "ID do projeto no Google Cloud"
}

variable "region" {
  type        = string
  description = "Regiao do bucket e dos datasets"
  default     = "southamerica-east1"
}

variable "tsv_path" {
  type        = string
  description = "Caminho do TSV relativo a terraform/gcp"
  default     = "../../data/vendas_raw.tsv"
}
