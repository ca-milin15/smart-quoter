from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend.functions.researcher_orchestrator.config import settings
from backend.functions.researcher_orchestrator.lambda_invoker import (
    LambdaInvocationError,
)
from backend.functions.researcher_orchestrator.routes import router
from backend.functions.researcher_orchestrator.workflow import (
    InvalidWorkerResponseError,
    QuoteNotFoundError,
    WorkflowInputError,
    WorkflowStateError,
)

app = FastAPI(title=settings.service_name)
app.include_router(router)


@app.exception_handler(QuoteNotFoundError)
async def quote_not_found(request: Request, error: QuoteNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(WorkflowInputError)
async def invalid_workflow_input(
    request: Request, error: WorkflowInputError
) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(error)})


@app.exception_handler(WorkflowStateError)
async def invalid_workflow_state(
    request: Request, error: WorkflowStateError
) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(InvalidWorkerResponseError)
async def invalid_worker_response(
    request: Request, error: InvalidWorkerResponseError
) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": str(error)})


@app.exception_handler(LambdaInvocationError)
async def lambda_invocation_failed(
    request: Request, error: LambdaInvocationError
) -> JSONResponse:
    status_code = 501 if error.remote_error_type == "NotImplementedError" else 502
    return JSONResponse(status_code=status_code, content={"detail": str(error)})


@app.exception_handler(NotImplementedError)
async def dependency_not_implemented(
    request: Request, error: NotImplementedError
) -> JSONResponse:
    return JSONResponse(status_code=501, content={"detail": str(error)})
