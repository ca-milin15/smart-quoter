from typing import Any

from backend.functions.researcher_b.service import process


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    return process(event)
