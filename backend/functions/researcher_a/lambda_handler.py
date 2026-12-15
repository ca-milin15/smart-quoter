from typing import Any

from mangum import Mangum

from backend.functions.researcher_a.app import app
from backend.functions.researcher_a.handler import handler as invoke_researcher

http_handler = Mangum(app)


def handler(event: dict[str, Any], context: Any) -> Any:
    if _is_api_gateway_event(event):
        return http_handler(event, context)
    return invoke_researcher(event, context)


def _is_api_gateway_event(event: dict[str, Any]) -> bool:
    return isinstance(event, dict) and (
        (event.get("version") == "2.0" and "requestContext" in event)
        or ("httpMethod" in event and "requestContext" in event)
    )
