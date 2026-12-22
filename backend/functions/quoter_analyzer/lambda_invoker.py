import json
from typing import Any, Protocol

import boto3

from backend.functions.quoter_analyzer.config import settings


class LambdaClient(Protocol):
    def invoke(self, **kwargs: Any) -> dict[str, Any]: ...


class HostLambdaInvoker:
    def __init__(
        self,
        client: LambdaClient | None = None,
        function_name: str | None = None,
    ) -> None:
        self._client = client if client is not None else boto3.client("lambda")
        self._function_name = function_name or settings.host_function_name

    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self._function_name:
            raise RuntimeError("QUOTER_HOST_FUNCTION_NAME must be configured.")
        response = self._client.invoke(
            FunctionName=self._function_name,
            InvocationType="RequestResponse",
            Payload=json.dumps(payload).encode("utf-8"),
        )
        response_payload = response.get("Payload")
        if response_payload is None:
            raise RuntimeError("The quoter_host Lambda returned no response payload.")
        raw_payload = response_payload.read()
        if hasattr(response_payload, "close"):
            response_payload.close()

        if response.get("FunctionError"):
            raise RuntimeError(
                f"The quoter_host Lambda failed: "
                f"{raw_payload.decode('utf-8', errors='replace')}"
            )
        result = json.loads(raw_payload)
        if not isinstance(result, dict):
            raise RuntimeError("The quoter_host Lambda response must be a JSON object.")
        return result
