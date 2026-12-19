# Standalone FastAPI Lambda projects

The backend contains one API project and six worker projects. Every project owns its FastAPI app, routes, configuration, schemas, Mangum adapter, native Lambda handler, README, and `requirements.txt`; the packages do not import runtime code from one another.

## Project layout

```text
backend/
  api/
  functions/
    researcher_orchestrator/
    researcher_a/
    researcher_b/
    quoter_analyzer/
    quoter_host/
    report_builder/
  tests/
```

The API project serves quote creation and feedback. Worker projects each expose `GET /health` and `POST /invoke` through FastAPI and also support direct JSON Lambda invocation. Their `lambda_handler.py` routes API Gateway events to Mangum and non-HTTP events to the worker's `handler(event, context)`.

## Graph responsibilities

| Lambda project | Role |
| --- | --- |
| `researcher_orchestrator` | Coordinate research, analysis, approval, feedback, and report Lambdas |
| `researcher_a` | Independent DeepSeek-oriented market-research worker |
| `researcher_b` | Independent Anthropic-oriented market-research worker |
| `quoter_analyzer` | Compare proposals and prepare the recommendation |
| `quoter_host` | Request human approval and process decisions |
| `report_builder` | Render and persist the approved report |

The orchestrator invokes both researchers concurrently through boto3, then dispatches analyzer and host work. Rejected proposals resume research with the feedback included. Quote state is persisted in DynamoDB across Lambda invocations. Diagram tool nodes remain within the researcher and report-builder projects.

Provider search, proposal analysis, and report rendering/storage are explicit TODOs: those workers raise `NotImplementedError` until their provider/output integrations are configured. The human approval step and cross-Lambda workflow plumbing are implemented.

## Local API and tests

From the repository root in PowerShell:

```powershell
python -m pip install -r backend\api\requirements.txt
python -m uvicorn backend.api.app:app --reload
python -m unittest discover -s backend\tests -t .
```

The API exposes `GET /health`, `POST /quotes`, and `POST /quotes/{quote_id}/feedback`; `/docs` shows its contract. Each worker can be run locally in the same way using its own app module, for example `backend.functions.researcher_a.app:app`.

## Lambda deployment

The six worker projects can be provisioned with Terraform from the repository root; see [`terraform/README.md`](../terraform/README.md). That configuration does not provision the separate API Lambda or API Gateway.

Package the repository-root import layout together with only the target project's source and its own dependencies (install that project's `requirements.txt` into its artifact). Configure these handlers:

```text
API:                       backend.api.lambda_handler.handler
researcher_orchestrator:   backend.functions.researcher_orchestrator.lambda_handler.handler
researcher_a:              backend.functions.researcher_a.lambda_handler.handler
researcher_b:              backend.functions.researcher_b.lambda_handler.handler
quoter_analyzer:           backend.functions.quoter_analyzer.lambda_handler.handler
quoter_host:               backend.functions.quoter_host.lambda_handler.handler
report_builder:            backend.functions.report_builder.lambda_handler.handler
```

Create a DynamoDB table with string partition key `quote_id`; set `QUOTE_STATE_TABLE` on the orchestrator Lambda. Configure the function names used by the orchestrator:

```text
RESEARCHER_A_FUNCTION_NAME
RESEARCHER_B_FUNCTION_NAME
QUOTER_ANALYZER_FUNCTION_NAME
QUOTER_HOST_FUNCTION_NAME
REPORT_BUILDER_FUNCTION_NAME
```

Set `RESEARCHER_ORCHESTRATOR_FUNCTION_NAME` on the API Lambda. Grant the API permission to invoke the orchestrator, and grant the orchestrator permission to invoke the five workers and read/write the quote-state table. The API Gateway HTTP API can route to the API Lambda; each worker app can be separately attached to API Gateway when direct HTTP access is needed.
