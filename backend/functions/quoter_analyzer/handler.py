from typing import Any

from backend.functions.quoter_analyzer.service import process


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    return process(event)
