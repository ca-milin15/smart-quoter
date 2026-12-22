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
python -m pip install -r backend\scripts\requirements.txt
.\backend\scripts\start-local.ps1
.\backend\scripts\check-health.ps1
python -m unittest discover -s backend\tests -t .
.\backend\scripts\stop-local.ps1
```

The launcher starts the apps on these addresses:

| Project | Health URL |
| --- | --- |
| API | `http://127.0.0.1:8000/health` |
| Researcher orchestrator | `http://127.0.0.1:8001/health` |
| Researcher A | `http://127.0.0.1:8002/health` |
| Researcher B | `http://127.0.0.1:8003/health` |
| Quoter analyzer | `http://127.0.0.1:8004/health` |
| Quoter host | `http://127.0.0.1:8005/health` |
| Report builder | `http://127.0.0.1:8006/health` |

`check-health.ps1` uses `curl.exe` and retries during startup. To check one service directly, for example:

```powershell
curl.exe --fail --silent --show-error http://127.0.0.1:8000/health
```

The start script leaves the servers running; use the stop script when finished. PIDs and logs are stored under `%TEMP%\smart-quoter-local-lambdas`, outside the repository. Each project also has its own `requirements.txt` for independent deployment.

The API exposes `GET /health`, `POST /quotes`, and `POST /quotes/{quote_id}/feedback`; `/docs` shows its contract. Worker health routes are available at `/health` on their assigned ports.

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
