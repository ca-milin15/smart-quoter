import json
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import boto3

from backend.functions.researcher_a.config import settings


class LambdaClient(Protocol):
    def invoke(self, **kwargs: Any) -> dict[str, Any]: ...


class LambdaInvoker:
    def __init__(
        self, client: LambdaClient | None = None, local_mode: bool | None = None
    ) -> None:
        self._local_mode = (
            settings.local_mode if local_mode is None else local_mode
        ) and client is None
        self._client = (
            None if self._local_mode else client or boto3.client("lambda")
        )

    def invoke(self, function_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self._local_mode:
            if function_name != "quoter_analyzer":
                raise RuntimeError(
                    f"No local service is configured for '{function_name}'."
                )
            return _invoke_local("http://127.0.0.1:8004", function_name, payload)
        if not function_name:
            raise RuntimeError("A Lambda function name must be configured.")
        response = self._client.invoke(
            FunctionName=function_name,
            InvocationType="RequestResponse",
            Payload=json.dumps(payload).encode("utf-8"),
        )
        response_payload = response.get("Payload")
        if response_payload is None:
            raise RuntimeError(f"Lambda '{function_name}' returned no response payload.")
        raw_payload = response_payload.read()
        if hasattr(response_payload, "close"):
            response_payload.close()
        if response.get("FunctionError"):
            raise RuntimeError(
                f"Lambda '{function_name}' failed: "
                f"{raw_payload.decode('utf-8', errors='replace')}"
            )
        result = json.loads(raw_payload)
        if not isinstance(result, dict):
            raise RuntimeError(f"Lambda '{function_name}' response must be a JSON object.")
        return result


def _invoke_local(
    base_url: str, function_name: str, payload: dict[str, Any]
) -> dict[str, Any]:
    request = Request(
        f"{base_url}/invoke",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=300) as response:
            raw_payload = response.read()
    except HTTPError as error:
        raw_error = error.read()
        error.close()
        try:
            response_body = json.loads(raw_error)
        except (UnicodeDecodeError, json.JSONDecodeError):
            response_body = {}
        detail = (
            response_body.get("detail", response_body.get("errorMessage"))
            if isinstance(response_body, dict)
            else None
        )
        body = str(detail) if detail else raw_error.decode("utf-8", errors="replace")
        if error.code == 501:
            raise NotImplementedError(body) from error
        raise RuntimeError(
            f"Local {function_name} failed (HTTP {error.code}): {body}"
        ) from error
    except URLError as error:
        raise RuntimeError(
            f"Could not reach local {function_name}: {error.reason}"
        ) from error
    result = json.loads(raw_payload)
    if not isinstance(result, dict):
        raise RuntimeError(f"Local '{function_name}' response must be a JSON object.")
    return result
