from typing import Any

from fastapi import APIRouter

from backend.functions.researcher_a.schemas import ResearchRequest
from backend.functions.researcher_a.service import process

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "function": "researcher_a"}


@router.post("/invoke")
def invoke_researcher(request: ResearchRequest) -> dict[str, Any]:
    return process(request.model_dump())
