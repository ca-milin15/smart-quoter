from typing import Any

from fastapi import APIRouter

from backend.functions.quoter_host.handler import handler as invoke_host
from backend.functions.quoter_host.schemas import HostRequest

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "function": "quoter_host"}


@router.post("/invoke")
def host_workflow(request: HostRequest) -> dict[str, Any]:
    return invoke_host(request.model_dump(exclude_none=True), None)
