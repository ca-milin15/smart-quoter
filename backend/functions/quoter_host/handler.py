from typing import Any

from backend.functions.quoter_host.lambda_invoker import (
    AnalyzerLambdaInvoker,
    ReportBuilderLambdaInvoker,
)
from backend.functions.quoter_host.service import process


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    result = process(event)
    if result.get("human_satisfied") is not True:
        if result.get("human_satisfied") is False:
            feedback_analysis = AnalyzerLambdaInvoker().invoke(
                {
                    "action": "process_feedback",
                    "quote_id": event.get("quote_id"),
                    "feedback": event.get("feedback"),
                    "proposal": event.get("proposal"),
                }
            )
            return {**result, "feedback_analysis": feedback_analysis}
        return result

    quote_id = event.get("quote_id")
    proposal = event.get("proposal")
    if quote_id is None and proposal is None:
        return result
    if not isinstance(quote_id, str) or not quote_id.strip() or proposal is None:
        raise ValueError(
            "quote_id and proposal are required to build an approved report."
        )

    report = ReportBuilderLambdaInvoker().invoke(
        {"quote_id": quote_id, "proposal": proposal}
    )
    return {**result, "report": report}
