from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend.functions.researcher_a.config import settings
from backend.functions.researcher_a.routes import router

app = FastAPI(title=settings.service_name)
app.include_router(router)


@app.exception_handler(NotImplementedError)
async def not_implemented(request: Request, error: NotImplementedError) -> JSONResponse:
    return JSONResponse(status_code=501, content={"detail": str(error)})
