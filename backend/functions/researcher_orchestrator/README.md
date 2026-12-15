# Researcher orchestrator Lambda

Owns the workflow state machine and invokes the five worker Lambdas synchronously through boto3. Both `handler(event, context)` direct invocations and the local/API Gateway FastAPI routes are available. Configure `QUOTE_STATE_TABLE` and the worker function-name environment variables listed in the backend README.
