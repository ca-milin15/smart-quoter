# Quoter host Lambda

Standalone FastAPI/Mangum project and direct Lambda worker for the human
approval/feedback step. Its `HuggingFaceService` uses `huggingface_hub` and
`openai/gpt-oss-20b` to draft the approval prompt. Rejected feedback is sent to
`quoter_analyzer` through `AnalyzerLambdaInvoker`; approved proposals go to
`report_builder` through `ReportBuilderLambdaInvoker`.

Set `HF_TOKEN` on this Lambda. Terraform injects
`QUOTER_ANALYZER_FUNCTION_NAME` and `REPORT_BUILDER_FUNCTION_NAME`. Human approval
remains an explicit input; the model does not make the decision.
