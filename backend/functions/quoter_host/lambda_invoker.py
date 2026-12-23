import json
from typing import Any, Protocol

import boto3

from backend.functions.quoter_host.config import settings


class LambdaClient(Protocol):
    def invoke(self, **kwargs: Any) -> dict[str, Any]: ...


class ReportBuilderLambdaInvoker:
    def __init__(
        self,
        client: LambdaClient | None = None,
        function_name: str | None = None,
    ) -> None:
        self._client = client if client is not None else boto3.client("lambda")
        self._function_name = function_name or settings.report_builder_function_name

    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self._function_name:
            raise RuntimeError("REPORT_BUILDER_FUNCTION_NAME must be configured.")
        response = self._client.invoke(
            FunctionName=self._function_name,
            InvocationType="RequestResponse",
            Payload=json.dumps(payload).encode("utf-8"),
        )
        response_payload = response.get("Payload")
        if response_payload is None:
            raise RuntimeError(
                "The report_builder Lambda returned no response payload."
            )
        raw_payload = response_payload.read()
        if hasattr(response_payload, "close"):
            response_payload.close()

        if response.get("FunctionError"):
            raise RuntimeError(
                f"The report_builder Lambda failed: "
                f"{raw_payload.decode('utf-8', errors='replace')}"
            )
        result = json.loads(raw_payload)
        if not isinstance(result, dict):
            raise RuntimeError(
                "The report_builder Lambda response must be a JSON object."
            )
        return result


class AnalyzerLambdaInvoker:
    def __init__(
        self,
        client: LambdaClient | None = None,
        function_name: str | None = None,
    ) -> None:
        self._client = client if client is not None else boto3.client("lambda")
        self._function_name = function_name or settings.analyzer_function_name

    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self._function_name:
            raise RuntimeError("QUOTER_ANALYZER_FUNCTION_NAME must be configured.")
        response = self._client.invoke(
            FunctionName=self._function_name,
            InvocationType="RequestResponse",
            Payload=json.dumps(payload).encode("utf-8"),
        )
        response_payload = response.get("Payload")
        if response_payload is None:
            raise RuntimeError("The quoter_analyzer Lambda returned no response payload.")
        raw_payload = response_payload.read()
        if hasattr(response_payload, "close"):
            response_payload.close()
        if response.get("FunctionError"):
            raise RuntimeError(
                f"The quoter_analyzer Lambda failed: "
                f"{raw_payload.decode('utf-8', errors='replace')}"
            )
        result = json.loads(raw_payload)
        if not isinstance(result, dict):
            raise RuntimeError("The quoter_analyzer Lambda response must be a JSON object.")
        return result
