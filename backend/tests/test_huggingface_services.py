import io
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from backend.functions.quoter_analyzer.service import (
    HuggingFaceService as AnalyzerHuggingFaceService,
)
from backend.functions.quoter_host.service import (
    HuggingFaceService as HostHuggingFaceService,
)
from backend.functions.report_builder.service import (
    HuggingFaceService as ReportHuggingFaceService,
)
from backend.functions.researcher_a.service import (
    HuggingFaceService as ResearcherAHuggingFaceService,
)
from backend.functions.researcher_b.service import (
    HuggingFaceService as ResearcherBHuggingFaceService,
)
from backend.functions.researcher_orchestrator.service import (
    HuggingFaceService as OrchestratorHuggingFaceService,
)
from backend.functions.researcher_a.lambda_invoker import LambdaInvoker
from backend.functions.researcher_a.service import process as process_researcher_a
from backend.functions.quoter_host.handler import handler as process_host


class FakeInferenceClient:
    def __init__(self, content: str) -> None:
        self.content = content
        self.arguments = None

    def chat_completion(self, **kwargs: object) -> SimpleNamespace:
        self.arguments = kwargs
        return SimpleNamespace(
            choices=[
                SimpleNamespace(message=SimpleNamespace(content=self.content))
            ]
        )


class FakeLambdaClient:
    def __init__(self) -> None:
        self.arguments = None

    def invoke(self, **kwargs: object) -> dict:
        self.arguments = kwargs
        return {"Payload": io.BytesIO(b'{"research_validation":"reviewed"}')}


class HuggingFaceServiceTests(unittest.TestCase):
    def test_all_worker_services_call_the_configured_chat_model(self) -> None:
        service_types = (
            OrchestratorHuggingFaceService,
            ResearcherAHuggingFaceService,
            ResearcherBHuggingFaceService,
            AnalyzerHuggingFaceService,
            HostHuggingFaceService,
            ReportHuggingFaceService,
        )
        for service_type in service_types:
            with self.subTest(service=service_type.__module__):
                client = FakeInferenceClient(" generated response ")
                result = service_type(
                    client=client,
                    token="hf-test-token",
                    model="openai/gpt-oss-20b",
                ).generate("Write a test response.")

                self.assertEqual(result, "generated response")
                self.assertEqual(
                    client.arguments["messages"],
                    [{"role": "user", "content": "Write a test response."}],
                )
                self.assertEqual(client.arguments["max_tokens"], 512)

    def test_missing_token_fails_before_network_request(self) -> None:
        client = FakeInferenceClient("should not be used")
        service = AnalyzerHuggingFaceService(client=client, token="")

        with self.assertRaisesRegex(NotImplementedError, "HF_TOKEN"):
            service.generate("prompt")
        self.assertIsNone(client.arguments)

    def test_researcher_sends_model_findings_to_analyzer(self) -> None:
        with (
            patch(
                "backend.functions.researcher_a.service.HuggingFaceService.generate",
                return_value="vendor research",
            ),
            patch(
                "backend.functions.researcher_a.service.settings",
                SimpleNamespace(
                    hf_token=None,
                    analyzer_function_name="analyzer-test",
                    hf_model="openai/gpt-oss-20b",
                ),
            ),
            patch(
                "backend.functions.researcher_a.service.LambdaInvoker"
            ) as lambda_invoker,
        ):
            lambda_invoker.return_value.invoke.return_value = {
                "research_validation": "reviewed"
            }
            result = process_researcher_a(
                {"quote_id": "q-1", "requirements": "workstation"}
            )

        self.assertEqual(result["offers"], [{"research": "vendor research"}])
        self.assertEqual(
            result["analysis_validation"], {"research_validation": "reviewed"}
        )
        lambda_invoker.return_value.invoke.assert_called_once_with(
            "analyzer-test",
            {
                "action": "validate_research",
                "quote_id": "q-1",
                "requirements": "workstation",
                "researcher_proposals": [{"research": "vendor research"}],
            },
        )

    def test_local_lambda_invoker_encodes_payload_and_decodes_response(self) -> None:
        client = FakeLambdaClient()
        result = LambdaInvoker(client=client).invoke(
            "analyzer-test", {"action": "check"}
        )

        self.assertEqual(result, {"research_validation": "reviewed"})
        self.assertEqual(client.arguments["FunctionName"], "analyzer-test")
        self.assertEqual(client.arguments["InvocationType"], "RequestResponse")
        self.assertEqual(json.loads(client.arguments["Payload"]), {"action": "check"})

    def test_rejected_feedback_is_forwarded_to_analyzer(self) -> None:
        with (
            patch(
                "backend.functions.quoter_host.handler.process",
                return_value={"human_satisfied": False},
            ),
            patch(
                "backend.functions.quoter_host.handler.AnalyzerLambdaInvoker"
            ) as analyzer_invoker,
        ):
            analyzer_invoker.return_value.invoke.return_value = {
                "feedback_analysis": "add warranty"
            }
            result = process_host(
                {
                    "action": "process_feedback",
                    "quote_id": "q-1",
                    "approved": False,
                    "feedback": "include a warranty",
                    "proposal": {"summary": "recommended offer"},
                },
                {},
            )

        self.assertEqual(
            result,
            {
                "human_satisfied": False,
                "feedback_analysis": {"feedback_analysis": "add warranty"},
            },
        )
        analyzer_invoker.return_value.invoke.assert_called_once_with(
            {
                "action": "process_feedback",
                "quote_id": "q-1",
                "feedback": "include a warranty",
                "proposal": {"summary": "recommended offer"},
            }
        )


if __name__ == "__main__":
    unittest.main()
