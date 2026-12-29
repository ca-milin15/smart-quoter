from typing import Any

from fastapi import APIRouter

from backend.functions.report_builder.handler import handler as invoke_report_builder
from backend.functions.report_builder.schemas import ReportRequest

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "function": "report_builder"}


@router.post("/invoke")
def build_report(request: ReportRequest) -> dict[str, Any]:
    return invoke_report_builder(request.model_dump(), None)
