# Researcher orchestrator Lambda

Owns the workflow state machine and invokes the five worker Lambdas synchronously through boto3. Both `handler(event, context)` direct invocations and the local/API Gateway FastAPI routes are available. Terraform supplies PostgreSQL connection settings through `POSTGRES_HOST`, `POSTGRES_PORT`, and `POSTGRES_DB`, and the AWS-managed credential secret ARN through `POSTGRES_SECRET_ARN`. The function reads the generated database credentials from Secrets Manager and creates its `quote_state` table when first used.
