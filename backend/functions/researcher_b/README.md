# Researcher B Lambda

Standalone FastAPI/Mangum project and direct Lambda worker. It uses
`HuggingFaceService` (`huggingface_hub`) with `openai/gpt-oss-20b` to draft
vendor-offer research, then uses its local `LambdaInvoker` to send the findings to
`quoter_analyzer` for validation. The returned object retains `quote_id`, `provider`,
and `offers`, with an additional `analysis_validation` result.

Set `HF_TOKEN` on this Lambda and `QUOTER_ANALYZER_FUNCTION_NAME` (Terraform injects
the latter). The old Anthropic and Serper settings are not required for this model
call. Provider/search integrations and independently verified vendor data remain
future work; the model prompt explicitly asks it not to invent URLs or prices.
