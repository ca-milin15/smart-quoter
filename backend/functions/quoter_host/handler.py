from typing import Any

from backend.functions.quoter_host.lambda_invoker import ReportBuilderLambdaInvoker
from backend.functions.quoter_host.service import process


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    result = process(event)
    if result.get("human_satisfied") is not True:
        return result

    quote_id = event.get("quote_id")
    proposal = event.get("proposal")
    if not isinstance(quote_id, str) or not quote_id.strip() or proposal is None:
        raise ValueError(
            "quote_id and proposal are required to build an approved report."
        )

    report = ReportBuilderLambdaInvoker().invoke(
        {"quote_id": quote_id, "proposal": proposal}
    )
    return {**result, "report": report}
