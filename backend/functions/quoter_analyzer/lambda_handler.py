from typing import Any

from mangum import Mangum

from backend.functions.quoter_analyzer.app import app
from backend.functions.quoter_analyzer.handler import handler as invoke_analyzer

http_handler = Mangum(app)


def handler(event: dict[str, Any], context: Any) -> Any:
    if _is_api_gateway_event(event):
        return http_handler(event, context)
    return invoke_analyzer(event, context)


def _is_api_gateway_event(event: dict[str, Any]) -> bool:
    return isinstance(event, dict) and (
        (event.get("version") == "2.0" and "requestContext" in event)
        or ("httpMethod" in event and "requestContext" in event)
    )
