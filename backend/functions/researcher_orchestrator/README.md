# Researcher orchestrator Lambda

Owns quote workflow state and synchronously invokes `researcher_a`, `researcher_b`,
`quoter_analyzer`, and `quoter_host` through its local `LambdaInvoker`. Researchers
run concurrently; the orchestrator combines their results, starts analysis, and
persists approval/workflow state in PostgreSQL. Rejected feedback restarts research;
approved quotes are completed by the host and report builder.

The project also provides a `HuggingFaceService` backed by `huggingface_hub` for
the configured `openai/gpt-oss-20b` model. Set `HF_TOKEN` in the Lambda environment
to use it. The orchestration state machine does not yet need a model-generated
summary, so its service is available for future workflow prompts without changing
the existing direct Lambda and HTTP contracts.

Terraform injects `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, and
`POSTGRES_SECRET_ARN`. The function reads the generated database credentials from
Secrets Manager and creates its `quote_state` table when first used.
