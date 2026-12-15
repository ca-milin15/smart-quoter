import json
from typing import Any, Protocol

import boto3

from backend.api.config import settings


class LambdaInvocationError(RuntimeError):
    def __init__(self, remote_error_type: str, remote_message: str) -> None:
        super().__init__(f"{remote_error_type}: {remote_message}")
        self.remote_error_type = remote_error_type
        self.remote_message = remote_message


class LambdaClient(Protocol):
    def invoke(self, **kwargs: Any) -> dict[str, Any]: ...


class OrchestratorLambdaClient:
    def __init__(
        self,
        client: LambdaClient | None = None,
        function_name: str | None = None,
    ) -> None:
        self._client = client if client is not None else boto3.client("lambda")
        self._function_name = function_name or settings.orchestrator_function_name

    def invoke(self, event: dict[str, Any]) -> dict[str, Any]:
        if not self._function_name:
            raise RuntimeError(
                "RESEARCHER_ORCHESTRATOR_FUNCTION_NAME must be configured."
            )
        response = self._client.invoke(
            FunctionName=self._function_name,
            InvocationType="RequestResponse",
            Payload=json.dumps(event).encode("utf-8"),
        )
        payload = response.get("Payload")
        if payload is None:
            raise RuntimeError("The orchestrator Lambda returned no response payload.")
        raw_payload = payload.read()
        if hasattr(payload, "close"):
            payload.close()
        if response.get("FunctionError"):
            error_type, message = _read_remote_error(raw_payload)
            raise LambdaInvocationError(error_type, message)

        result = json.loads(raw_payload)
        if not isinstance(result, dict):
            raise RuntimeError("The orchestrator Lambda response must be a JSON object.")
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
