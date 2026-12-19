import json
from typing import Any, Protocol

import boto3

from backend.functions.researcher_orchestrator.config import settings


FUNCTION_NAMES = {
    "researcher_a": settings.researcher_a_function,
    "researcher_b": settings.researcher_b_function,
    "quoter_analyzer": settings.analyzer_function,
    "quoter_host": settings.host_function,
    "report_builder": settings.report_builder_function,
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
    ) -> None:
        self._client = client if client is not None else boto3.client("lambda")
        if function_names is None:
            self._function_names = {
                name: function_name
                for name, function_name in FUNCTION_NAMES.items()
                if function_name
            }
        else:
            self._function_names = function_names

    def invoke(self, function_name: str, payload: dict[str, Any]) -> dict[str, Any]:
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
