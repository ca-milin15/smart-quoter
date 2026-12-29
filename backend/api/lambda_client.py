import json
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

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
        local_mode: bool | None = None,
    ) -> None:
        self._local_mode = (
            getattr(settings, "local_mode", False) if local_mode is None else local_mode
        ) and client is None
        self._client = (
            None if self._local_mode else client or boto3.client("lambda")
        )
        self._function_name = function_name or getattr(
            settings, "orchestrator_function_name", None
        )

    def invoke(self, event: dict[str, Any]) -> dict[str, Any]:
        if self._local_mode:
            return self._invoke_local(event)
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

    def _invoke_local(self, event: dict[str, Any]) -> dict[str, Any]:
        request = Request(
            f"{settings.orchestrator_local_url.rstrip('/')}/invoke",
            data=json.dumps(event).encode("utf-8"),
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
            detail = (
                body.get("detail", body.get("errorMessage"))
                if isinstance(body, dict)
                else None
            )
            remote_error_type = {
                400: "WorkflowInputError",
                404: "QuoteNotFoundError",
                409: "WorkflowStateError",
                501: "NotImplementedError",
                502: "InvalidWorkerResponseError",
            }.get(error.code, "LocalServiceError")
            raise LambdaInvocationError(
                remote_error_type,
                str(detail) if detail else f"Local orchestrator returned HTTP {error.code}.",
            ) from error
        except URLError as error:
            raise RuntimeError(
                f"Could not reach the local orchestrator at "
                f"{settings.orchestrator_local_url}: {error.reason}"
            ) from error

        result = json.loads(raw_payload)
        if not isinstance(result, dict):
            raise RuntimeError("The local orchestrator response must be a JSON object.")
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
