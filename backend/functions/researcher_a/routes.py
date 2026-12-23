from typing import Any

from fastapi import APIRouter

from backend.functions.researcher_a.handler import handler as invoke_worker
from backend.functions.researcher_a.schemas import ResearchRequest

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "function": "researcher_a"}


@router.post("/invoke")
def invoke_researcher(request: ResearchRequest) -> dict[str, Any]:
    return invoke_worker(request.model_dump(), None)
