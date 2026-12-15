from typing import Any

from fastapi import APIRouter

from backend.functions.quoter_analyzer.schemas import AnalysisRequest
from backend.functions.quoter_analyzer.service import process

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "function": "quoter_analyzer"}


@router.post("/invoke")
def analyze(request: AnalysisRequest) -> dict[str, Any]:
    return process(request.model_dump())
