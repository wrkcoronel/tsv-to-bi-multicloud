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
    "enviado_em",
  ]
}

resource "random_id" "sufixo" {
  byte_length = 4
}

resource "aws_s3_bucket" "dados" {
  bucket        = "tsv-bi-multicloud-${random_id.sufixo.hex}"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "dados" {
  bucket                  = aws_s3_bucket.dados.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_glue_catalog_database" "banco" {
  for_each = toset(["raw", "vendas"])

  name = each.value
}

resource "aws_glue_catalog_table" "vendas_raw" {
  name          = "vendas_raw"
  database_name = aws_glue_catalog_database.banco["raw"].name
  table_type    = "EXTERNAL_TABLE"

  parameters = {
    EXTERNAL                 = "TRUE"
    "skip.header.line.count" = "1"
  }

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.dados.bucket}/raw/vendas_raw/"
    input_format  = "org.apache.hadoop.mapred.TextInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat"

    ser_de_info {
      serialization_library = "org.apache.hadoop.hive.serde2.OpenCSVSerde"
      parameters = {
        separatorChar = "\t"
        quoteChar     = "\""
      }
    }

    dynamic "columns" {
      for_each = local.colunas
      content {
        name = columns.value
        type = "string"
      }
    }
  }
}

resource "aws_athena_workgroup" "vendas" {
  name          = "tsv-bi"
  force_destroy = true

  configuration {
    enforce_workgroup_configuration    = true
    bytes_scanned_cutoff_per_query     = var.limite_bytes_consulta
    publish_cloudwatch_metrics_enabled = false

    result_configuration {
      output_location = "s3://${aws_s3_bucket.dados.bucket}/athena-results/"
    }
  }
}
