from typing import Any

from backend.functions.quoter_analyzer.lambda_invoker import HostLambdaInvoker
from backend.functions.quoter_analyzer.service import process


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    analysis = process(event)
    if event.get("action") in {"validate_research", "process_feedback"}:
        return analysis
    if "proposal" not in analysis or analysis["proposal"] is None:
        raise RuntimeError("quoter_analyzer result must include a proposal.")

    approval = HostLambdaInvoker().invoke(
        {
            "action": "request_approval",
            "quote_id": event["quote_id"],
            "proposal": analysis["proposal"],
        }
    )
    return {**analysis, **approval}
