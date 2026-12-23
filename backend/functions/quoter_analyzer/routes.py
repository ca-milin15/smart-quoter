from typing import Any

from fastapi import APIRouter

from backend.functions.quoter_analyzer.handler import handler as invoke_analyzer
from backend.functions.quoter_analyzer.schemas import AnalysisRequest

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "function": "quoter_analyzer"}


@router.post("/invoke")
def analyze(request: AnalysisRequest) -> dict[str, Any]:
    return invoke_analyzer(request.model_dump(exclude_none=True), None)
