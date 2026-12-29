from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.config import settings
from backend.api.lambda_client import LambdaInvocationError
from backend.api.routes import router


def create_app(local_mode: bool | None = None) -> FastAPI:
    use_local_mode = settings.local_mode if local_mode is None else local_mode
    application = FastAPI(title=settings.service_name, version="0.2.0")
    if use_local_mode:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.local_cors_origins),
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Content-Type"],
        )
    application.include_router(router)

    @application.exception_handler(LambdaInvocationError)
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

    return application


app = create_app()
