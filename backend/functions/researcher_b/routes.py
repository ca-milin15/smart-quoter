from typing import Any

from fastapi import APIRouter

from backend.functions.researcher_b.schemas import ResearchRequest
from backend.functions.researcher_b.service import process

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "function": "researcher_b"}


@router.post("/invoke")
def invoke_researcher(request: ResearchRequest) -> dict[str, Any]:
    return process(request.model_dump())
