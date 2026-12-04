variable "region" {
  type        = string
  description = "Regiao do bucket, do Glue e do Athena"
  default     = "us-east-2"
}

variable "limite_bytes_consulta" {
  type        = number
  description = "Maximo de bytes lidos por consulta no Athena"
  default     = 2147483648
}
