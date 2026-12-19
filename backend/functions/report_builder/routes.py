from typing import Any

from fastapi import APIRouter

from backend.functions.report_builder.schemas import ReportRequest
from backend.functions.report_builder.service import process

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "function": "report_builder"}


@router.post("/invoke")
def build_report(request: ReportRequest) -> dict[str, Any]:
    return process(request.model_dump())
