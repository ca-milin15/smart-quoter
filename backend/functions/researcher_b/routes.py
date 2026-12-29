from typing import Any

from fastapi import APIRouter

from backend.functions.researcher_b.handler import handler as invoke_worker
from backend.functions.researcher_b.schemas import ResearchRequest

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "function": "researcher_b"}


@router.post("/invoke")
def invoke_researcher(request: ResearchRequest) -> dict[str, Any]:
    return invoke_worker(request.model_dump(), None)
