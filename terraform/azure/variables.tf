variable "region" {
  type        = string
  description = "Regiao do grupo de recursos e do banco"
  default     = "brazilsouth"
}

variable "meu_ip" {
  type        = string
  description = "IP publico liberado no firewall do servidor SQL"
}

variable "admin_login" {
  type        = string
  description = "Nome exibido do administrador Entra ID"
  default     = "admin-entra"
}
