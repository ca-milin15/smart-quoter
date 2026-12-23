resource "aws_s3_bucket" "vector_storage" {
  bucket = var.vector_bucket_name != "" ? var.vector_bucket_name : "${local.name_prefix}-embeddings-${data.aws_caller_identity.current.account_id}-${var.aws_region}"

  tags = merge(local.common_tags, { Purpose = "Future embedding and vector data" })
}

resource "aws_s3_bucket_public_access_block" "vector_storage" {
  bucket                  = aws_s3_bucket.vector_storage.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "vector_storage" {
  bucket = aws_s3_bucket.vector_storage.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "vector_storage" {
  bucket = aws_s3_bucket.vector_storage.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_policy" "vector_storage_tls" {
  bucket = aws_s3_bucket.vector_storage.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "DenyInsecureTransport"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource = [
        aws_s3_bucket.vector_storage.arn,
        "${aws_s3_bucket.vector_storage.arn}/*",
      ]
      Condition = {
        Bool = { "aws:SecureTransport" = "false" }
      }
    }]
  })
}
