import json
from typing import Any, Protocol

import boto3


class LambdaClient(Protocol):
    def invoke(self, **kwargs: Any) -> dict[str, Any]: ...


class LambdaInvoker:
    def __init__(self, client: LambdaClient | None = None) -> None:
        self._client = client if client is not None else boto3.client("lambda")

    def invoke(self, function_name: str, payload: dict[str, Any]) -> dict[str, Any]:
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
