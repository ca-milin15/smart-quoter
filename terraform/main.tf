data "aws_partition" "current" {}
data "aws_caller_identity" "current" {}

locals {
  name_prefix = "${var.project_name}-${var.environment}"

  functions = {
    api = {
      handler = "backend.api.lambda_handler.handler"
    }
    researcher_orchestrator = {
      handler = "backend.functions.researcher_orchestrator.lambda_handler.handler"
    }
    researcher_a = {
      handler = "backend.functions.researcher_a.lambda_handler.handler"
    }
    researcher_b = {
      handler = "backend.functions.researcher_b.lambda_handler.handler"
    }
    quoter_analyzer = {
      handler = "backend.functions.quoter_analyzer.lambda_handler.handler"
    }
    quoter_host = {
      handler = "backend.functions.quoter_host.lambda_handler.handler"
    }
    report_builder = {
      handler = "backend.functions.report_builder.lambda_handler.handler"
    }
  }

  function_names = {
    for name in keys(local.functions) :
    name => "${local.name_prefix}-${name == "researcher_orchestrator" ? "orchestrator" : name}"
  }

  artifact_paths = {
    for name in keys(local.functions) :
    name => "${path.module}/dist/${name}.zip"
  }

  package_hashes = {
    for name, path in local.artifact_paths :
    name => filebase64sha256(path)
  }

  package_keys = {
    for name, path in local.artifact_paths :
    name => "lambda/${name}/${filesha256(path)}.zip"
  }

  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
}

resource "aws_s3_bucket" "artifacts" {
  bucket        = var.artifact_bucket_name
  force_destroy = false
  tags          = local.common_tags
}

resource "aws_s3_bucket_public_access_block" "artifacts" {
  bucket                  = aws_s3_bucket.artifacts.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_object" "package" {
  for_each = local.functions

  bucket      = aws_s3_bucket.artifacts.id
  key         = local.package_keys[each.key]
  source      = local.artifact_paths[each.key]
  source_hash = local.package_hashes[each.key]

  depends_on = [aws_s3_bucket_versioning.artifacts]
}

resource "aws_iam_role" "function" {
  for_each = local.functions

  name = local.function_names[each.key]

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "lambda.amazonaws.com"
      }
      Action = "sts:AssumeRole"
    }]
  })

  tags = merge(local.common_tags, { Function = each.key })

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_iam_role_policy_attachment" "basic_execution" {
  for_each = local.functions

  role       = aws_iam_role.function[each.key].name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "orchestrator_access" {
  name = "${local.function_names.researcher_orchestrator}-access"
  role = aws_iam_role.function["researcher_orchestrator"].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "lambda:InvokeFunction"
        ]
        Resource = [
          aws_lambda_function.worker["researcher_a"].arn,
          aws_lambda_function.worker["researcher_b"].arn,
          aws_lambda_function.worker["quoter_analyzer"].arn,
          aws_lambda_function.worker["quoter_host"].arn,
          aws_lambda_function.worker["report_builder"].arn
        ]
      },
      {
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = aws_db_instance.postgres.master_user_secret[0].secret_arn
      }
    ]
  })
}

resource "aws_iam_role_policy" "api_invoke_orchestrator" {
  name = "${local.function_names.api}-invoke-orchestrator"
  role = aws_iam_role.function["api"].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["lambda:InvokeFunction"]
      Resource = aws_lambda_function.worker["researcher_orchestrator"].arn
    }]
  })
}

resource "aws_iam_role_policy" "analyzer_invoke_host" {
  name = "${local.function_names.quoter_analyzer}-invoke-host"
  role = aws_iam_role.function["quoter_analyzer"].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["lambda:InvokeFunction"]
      Resource = aws_lambda_function.worker["quoter_host"].arn
    }]
  })
}

resource "aws_iam_role_policy" "researchers_invoke_analyzer" {
  for_each = toset(["researcher_a", "researcher_b"])

  name = "${local.function_names[each.key]}-invoke-analyzer"
  role = aws_iam_role.function[each.key].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["lambda:InvokeFunction"]
      Resource = aws_lambda_function.worker["quoter_analyzer"].arn
    }]
  })
}

resource "aws_iam_role_policy" "host_invoke_analyzer" {
  name = "${local.function_names.quoter_host}-invoke-analyzer"
  role = aws_iam_role.function["quoter_host"].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["lambda:InvokeFunction"]
      Resource = aws_lambda_function.worker["quoter_analyzer"].arn
    }]
  })
}

resource "aws_iam_role_policy" "host_invoke_report_builder" {
  name = "${local.function_names.quoter_host}-invoke-report-builder"
  role = aws_iam_role.function["quoter_host"].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["lambda:InvokeFunction"]
      Resource = aws_lambda_function.worker["report_builder"].arn
    }]
  })
}

resource "aws_iam_role_policy" "report_builder_write_report" {
  name = "${local.function_names.report_builder}-write-report"
  role = aws_iam_role.function["report_builder"].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["s3:PutObject"]
      Resource = "${aws_s3_bucket.report_storage.arn}/*"
    }]
  })
}

resource "aws_lambda_function" "worker" {
  for_each = local.functions

  function_name = local.function_names[each.key]
  role          = aws_iam_role.function[each.key].arn
  handler       = each.value.handler
  runtime       = var.lambda_runtime
  architectures = ["x86_64"]
  memory_size   = var.lambda_memory_size
  timeout       = var.lambda_timeout

  s3_bucket         = aws_s3_bucket.artifacts.id
  s3_key            = aws_s3_object.package[each.key].key
  s3_object_version = aws_s3_object.package[each.key].version_id
  source_code_hash  = local.package_hashes[each.key]

  environment {
    variables = local.lambda_environment[each.key]
  }

  dynamic "vpc_config" {
    for_each = each.key == "researcher_orchestrator" ? [true] : []

    content {
      subnet_ids         = aws_subnet.private[*].id
      security_group_ids = [aws_security_group.orchestrator_lambda.id]
    }
  }

  tags = merge(local.common_tags, { Function = each.key })

  lifecycle {
    create_before_destroy = true
  }

  depends_on = [
    aws_iam_role_policy_attachment.basic_execution,
    aws_iam_role_policy_attachment.orchestrator_vpc_access,
  ]
}
