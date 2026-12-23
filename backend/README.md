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
| `researcher_orchestrator` | Fan out research, aggregate results, and persist approval/workflow state |
| `researcher_a` | Independent DeepSeek-oriented market-research worker |
| `researcher_b` | Independent Anthropic-oriented market-research worker |
| `quoter_analyzer` | Compare proposals, prepare the recommendation, and invoke the host |
| `quoter_host` | Request/process human decisions and invoke the report builder after approval |
| `report_builder` | Render and persist the approved report |

The orchestrator invokes both researchers concurrently through boto3, aggregates their results, and invokes the analyzer. The analyzer invokes the host to request approval; after an approved resume, the host invokes the report builder. Rejected proposals resume research with the feedback included. Quote state is persisted in PostgreSQL across Lambda invocations. Diagram tool nodes remain within the researcher and report-builder projects.

Provider search, proposal analysis, and report rendering/storage are explicit TODOs: those workers raise `NotImplementedError` until their provider/output integrations are configured. The human approval step and per-function Lambda invocation plumbing are implemented, but the analyzer TODO currently prevents its host invocation from running, and the report-builder TODO prevents report generation.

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

## AWS deployment

The Terraform configuration deploys the API Lambda, API Gateway HTTP API, six worker Lambdas, private PostgreSQL quote-state storage, and the required IAM/networking resources. Follow [`terraform/README.md`](../terraform/README.md) to configure `terraform/terraform.tfvars`, package the Lambda projects, and apply the infrastructure.

The orchestrator uses the `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, and `POSTGRES_SECRET_ARN` values Terraform injects. RDS generates its password and stores it in Secrets Manager. The API Lambda uses `RESEARCHER_ORCHESTRATOR_FUNCTION_NAME`; Terraform also configures the worker function names and least-privilege invocation permissions.

Existing DynamoDB quote state is retained but is not copied into PostgreSQL. The application creates the PostgreSQL `quote_state` table on its first operation; migrate any existing records before relying on them in production.
