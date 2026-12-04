variable "project_id" {
  type        = string
  description = "ID do projeto no Google Cloud"
}

variable "region" {
  type        = string
  description = "Regiao dos datasets"
  default     = "southamerica-east1"
}
