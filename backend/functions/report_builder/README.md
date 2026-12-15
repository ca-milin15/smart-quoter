# Report builder Lambda

Standalone FastAPI/Mangum project and direct Lambda worker for rendering an approved proposal. Set `REPORT_BUCKET` when implementing S3 output; report rendering and storage currently raise `NotImplementedError`.
