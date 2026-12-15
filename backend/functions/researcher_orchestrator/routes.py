from typing import Any

from fastapi import APIRouter

from backend.functions.researcher_orchestrator.handler import handler
from backend.functions.researcher_orchestrator.schemas import WorkflowRequest

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "function": "researcher_orchestrator"}


@router.post("/invoke")
def invoke_workflow(request: WorkflowRequest) -> dict[str, Any]:
    return handler(request.model_dump(exclude_none=True), None)
