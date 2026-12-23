resource "aws_s3_bucket" "report_storage" {
  bucket = var.report_bucket_name != "" ? var.report_bucket_name : "${local.name_prefix}-reports-${data.aws_caller_identity.current.account_id}-${var.aws_region}"

  tags = merge(local.common_tags, { Purpose = "Generated quote reports" })
}

resource "aws_s3_bucket_public_access_block" "report_storage" {
  bucket                  = aws_s3_bucket.report_storage.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "report_storage" {
  bucket = aws_s3_bucket.report_storage.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "report_storage" {
  bucket = aws_s3_bucket.report_storage.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_policy" "report_storage_tls" {
  bucket = aws_s3_bucket.report_storage.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "DenyInsecureTransport"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource = [
        aws_s3_bucket.report_storage.arn,
        "${aws_s3_bucket.report_storage.arn}/*",
      ]
      Condition = {
        Bool = { "aws:SecureTransport" = "false" }
      }
    }]
  })
}
