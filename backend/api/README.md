# SmartQuoter API Lambda

FastAPI routes are adapted to API Gateway HTTP API events through `lambda_handler.handler`. Configure `RESEARCHER_ORCHESTRATOR_FUNCTION_NAME` with the orchestrator Lambda name and grant this function `lambda:InvokeFunction` permission for that target.

Routes: `GET /health`, `POST /quotes`, and `POST /quotes/{quote_id}/feedback`.
