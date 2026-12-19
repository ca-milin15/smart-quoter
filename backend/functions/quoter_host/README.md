# Quoter host Lambda

Standalone FastAPI/Mangum project and direct Lambda worker for the human approval/feedback step. The API submits an explicit `approved` decision; rejected proposals require feedback before the orchestrator resumes research.
