output "lambda_function_names" {
  description = "Lambda function names keyed by the API or worker project."
  value       = { for name, function in aws_lambda_function.worker : name => function.function_name }
}

output "lambda_function_arns" {
  description = "Lambda function ARNs keyed by the API or worker project."
  value       = { for name, function in aws_lambda_function.worker : name => function.arn }
}

output "api_base_url" {
  description = "Public API Gateway HTTP API endpoint."
  value       = aws_apigatewayv2_api.http.api_endpoint
}

output "postgres_endpoint" {
  description = "Private PostgreSQL endpoint hostname."
  value       = aws_db_instance.postgres.address
}

output "postgres_database_name" {
  description = "Name of the PostgreSQL database used by the orchestrator."
  value       = aws_db_instance.postgres.db_name
}

output "legacy_quote_state_table_name" {
  description = "Retained legacy DynamoDB table name; it is no longer used by the application."
  value       = aws_dynamodb_table.legacy_quote_state.name
}

output "artifact_bucket_name" {
  description = "S3 bucket containing versioned Lambda deployment packages."
  value       = aws_s3_bucket.artifacts.id
}

output "vector_bucket_name" {
  description = "Private S3 bucket reserved for future embedding/vector data."
  value       = aws_s3_bucket.vector_storage.id
}

output "report_bucket_name" {
  description = "Private S3 bucket containing generated quote reports."
  value       = aws_s3_bucket.report_storage.id
}
