from typing import Any

from backend.functions.report_builder.file_tool import build_report_file
from backend.functions.report_builder.schemas import ReportRequest


def process(event: dict[str, Any]) -> dict[str, Any]:
    request = ReportRequest(**event)
    report_location = build_report_file(request.proposal, request.quote_id)
    return {"report_location": report_location}
