# Report builder Lambda

Standalone FastAPI/Mangum project and direct Lambda worker for rendering an
approved proposal. Its `HuggingFaceService` uses `huggingface_hub` and
`openai/gpt-oss-20b` to draft report text. A function-local `LambdaInvoker` is
available for future downstream integrations; this project has no outbound Lambda
call in the current workflow.

Set `HF_TOKEN` on this Lambda. `REPORT_BUCKET` is optional configuration for a
future S3 output implementation. Rendering and storage still depend on the
`file_tool` implementation and currently raise `NotImplementedError`.
