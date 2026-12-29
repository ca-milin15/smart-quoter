from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend.functions.quoter_host.config import settings
from backend.functions.quoter_host.routes import router
from backend.functions.quoter_host.service import HostInputError

app = FastAPI(title=settings.service_name)
app.include_router(router)


@app.exception_handler(HostInputError)
async def invalid_host_request(request: Request, error: HostInputError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.exception_handler(NotImplementedError)
async def dependency_not_implemented(
    request: Request, error: NotImplementedError
) -> JSONResponse:
    return JSONResponse(status_code=501, content={"detail": str(error)})
