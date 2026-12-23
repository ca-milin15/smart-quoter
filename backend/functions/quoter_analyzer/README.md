# Quoter analyzer Lambda

Standalone FastAPI/Mangum project and direct Lambda worker for proposal validation
and comparison. Its `HuggingFaceService` uses `huggingface_hub` and the configured
`openai/gpt-oss-20b` model. It accepts internal `validate_research` and
`process_feedback` actions from researcher and host Lambdas, and the normal analysis
request from the orchestrator. Normal analysis invokes `quoter_host` through the
local `HostLambdaInvoker` to request human review.

Set `HF_TOKEN` on this Lambda; Terraform injects
`QUOTER_HOST_FUNCTION_NAME`. The prior `OPENAI_API_KEY` is not used by this model
integration. Analysis and validation are model-generated and are not a substitute
for verified vendor data or human review.
