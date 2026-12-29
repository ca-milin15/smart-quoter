# Report builder Lambda

Standalone FastAPI/Mangum project and direct Lambda worker for rendering an
approved proposal. Its `HuggingFaceService` uses `huggingface_hub` and
`openai/gpt-oss-20b` to draft report text. A function-local `LambdaInvoker` is
available for future downstream integrations; this project has no outbound Lambda
call in the current workflow.

Set `HF_TOKEN` on this Lambda. Terraform configures `REPORT_BUCKET` and grants
this function permission to upload generated PDFs to its private, encrypted S3
bucket. `report_bucket_name` can select a bucket name; otherwise Terraform derives
one from the project, account, and region.
