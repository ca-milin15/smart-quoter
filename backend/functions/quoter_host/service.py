from typing import Any

from backend.functions.quoter_host.schemas import HostRequest


class HostInputError(ValueError):
    pass


def process(event: dict[str, Any]) -> dict[str, Any]:
    request = HostRequest(**event)
    if request.action == "request_approval":
        if request.proposal is None:
            raise ValueError("proposal is required.")
        return {
            "status": "awaiting_approval",
            "message": "Review the proposal and approve it or submit feedback.",
        }

    if request.approved is None:
        raise HostInputError("approved must be a boolean.")
    if not request.approved and not (request.feedback and request.feedback.strip()):
        raise HostInputError("feedback is required when the quote is not approved.")
    return {"human_satisfied": request.approved}
