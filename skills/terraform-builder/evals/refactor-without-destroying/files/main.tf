provider "aws" {
  region = "sa-east-1"
}

variable "buckets" {
  default = ["loja-fotos-prod", "loja-notas-prod", "loja-logs-prod"]
}

variable "enable_force_destroy" {
  default = false
}

resource "aws_s3_bucket" "bucket" {
  count         = length(var.buckets)
  bucket        = var.buckets[count.index]
  force_destroy = var.enable_force_destroy
}

resource "aws_ssm_parameter" "db_password" {
  name  = "/loja/db/password"
  type  = "SecureString"
  value = "example-fictitious-123"
}

output "bucket_0" {
  value = aws_s3_bucket.bucket[0].id
}
