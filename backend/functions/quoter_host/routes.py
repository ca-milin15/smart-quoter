from typing import Any

from fastapi import APIRouter

from backend.functions.quoter_host.schemas import HostRequest
from backend.functions.quoter_host.service import process

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "function": "quoter_host"}


@router.post("/invoke")
def host_workflow(request: HostRequest) -> dict[str, Any]:
    return process(request.model_dump(exclude_none=True))
