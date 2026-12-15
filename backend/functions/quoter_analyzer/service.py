from typing import Any

from backend.functions.quoter_analyzer.schemas import AnalysisRequest


def process(event: dict[str, Any]) -> dict[str, Any]:
    AnalysisRequest(**event)
    raise NotImplementedError(
        "TODO: compare offers and produce the recommended proposal."
    )
