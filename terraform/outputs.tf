output "lambda_function_names" {
  description = "Lambda function names keyed by worker project."
  value       = { for name, function in aws_lambda_function.worker : name => function.function_name }
}

output "lambda_function_arns" {
  description = "Lambda function ARNs keyed by worker project."
  value       = { for name, function in aws_lambda_function.worker : name => function.arn }
}

output "quote_state_table_name" {
  description = "Name of the DynamoDB table used by researcher_orchestrator."
  value       = aws_dynamodb_table.quote_state.name
}

output "artifact_bucket_name" {
  description = "S3 bucket containing versioned Lambda deployment packages."
  value       = aws_s3_bucket.artifacts.id
}
