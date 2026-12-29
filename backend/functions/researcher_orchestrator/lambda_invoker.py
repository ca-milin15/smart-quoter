import json
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import boto3

from backend.functions.researcher_orchestrator.config import settings


FUNCTION_NAMES = {
    "researcher_a": settings.researcher_a_function,
    "researcher_b": settings.researcher_b_function,
    "quoter_analyzer": settings.analyzer_function,
    "quoter_host": settings.host_function,
}
LOCAL_URLS = {
    "researcher_a": "http://127.0.0.1:8002",
    "researcher_b": "http://127.0.0.1:8003",
    "quoter_analyzer": "http://127.0.0.1:8004",
    "quoter_host": "http://127.0.0.1:8005",
}


class LambdaClient(Protocol):
    def invoke(self, **kwargs: Any) -> dict[str, Any]: ...


class LambdaInvocationError(RuntimeError):
    def __init__(self, function_name: str, error_type: str, message: str) -> None:
        super().__init__(f"{function_name} failed ({error_type}): {message}")
        self.remote_error_type = error_type
        self.remote_message = message


class LambdaInvoker:
    def __init__(
        self,
        client: LambdaClient | None = None,
        function_names: dict[str, str] | None = None,
        local_mode: bool | None = None,
    ) -> None:
        self._local_mode = (
            settings.local_mode if local_mode is None else local_mode
        ) and client is None
        self._client = (
            None if self._local_mode else client or boto3.client("lambda")
        )
        if function_names is None:
            self._function_names = {
                name: function_name
                for name, function_name in FUNCTION_NAMES.items()
                if function_name
            }
        else:
            self._function_names = function_names

    def invoke(self, function_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self._local_mode:
            return self._invoke_local(function_name, payload)
        target_name = self._function_names.get(function_name)
        if not target_name:
            raise RuntimeError(
                f"No Lambda function name is configured for '{function_name}'."
            )
        response = self._client.invoke(
            FunctionName=target_name,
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
            error_type, message = _read_remote_error(raw_payload)
            if error_type == "NotImplementedError":
                raise NotImplementedError(f"{function_name}: {message}")
            raise LambdaInvocationError(function_name, error_type, message)
        result = json.loads(raw_payload)
        if not isinstance(result, dict):
            raise RuntimeError(
                f"Lambda '{function_name}' returned JSON that is not an object."
            )
        return result

    def _invoke_local(
        self, function_name: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        base_url = LOCAL_URLS.get(function_name)
        if not base_url:
            raise RuntimeError(f"No local service is configured for '{function_name}'.")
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
            raw_payload = error.read()
            error.close()
            try:
                body = json.loads(raw_payload)
            except (UnicodeDecodeError, json.JSONDecodeError):
                body = {}
            detail = body.get("detail") if isinstance(body, dict) else None
            message = str(detail) if detail else f"HTTP {error.code}"
            if error.code == 501:
                raise NotImplementedError(f"{function_name}: {message}") from error
            raise LambdaInvocationError(
                function_name, "LocalServiceError", message
            ) from error
        except URLError as error:
            raise RuntimeError(
                f"Could not reach local {function_name} at {base_url}: {error.reason}"
            ) from error
        result = json.loads(raw_payload)
        if not isinstance(result, dict):
            raise RuntimeError(
                f"Local '{function_name}' response must be a JSON object."
            )
        return result


def _read_remote_error(raw_payload: bytes) -> tuple[str, str]:
    try:
        error_body = json.loads(raw_payload)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "LambdaFunctionError", raw_payload.decode("utf-8", errors="replace")
    if not isinstance(error_body, dict):
        return "LambdaFunctionError", str(error_body)
    return (
        str(error_body.get("errorType", "LambdaFunctionError")),
        str(error_body.get("errorMessage", "Lambda invocation failed.")),
    )
