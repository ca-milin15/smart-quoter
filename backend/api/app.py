from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend.api.config import settings
from backend.api.routes import router
from backend.api.lambda_client import LambdaInvocationError

app = FastAPI(title=settings.service_name, version="0.2.0")
app.include_router(router)


@app.exception_handler(LambdaInvocationError)
async def handle_lambda_invocation_error(
    request: Request, error: LambdaInvocationError
) -> JSONResponse:
    remote_error = error.remote_error_type.rsplit(".", maxsplit=1)[-1]
    status_codes = {
        "QuoteNotFoundError": 404,
        "WorkflowInputError": 400,
        "WorkflowStateError": 409,
        "InvalidWorkerResponseError": 502,
        "LambdaInvocationError": 502,
        "NotImplementedError": 501,
    }
    status_code = status_codes.get(remote_error, 502)
    return JSONResponse(
        status_code=status_code,
        content={"detail": error.remote_message},
    )
