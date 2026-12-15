from typing import Any

from backend.functions.report_builder.service import process


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    return process(event)
