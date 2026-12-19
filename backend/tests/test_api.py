import unittest
import io
import json
from typing import Any

from backend.api.app import app
from backend.api.lambda_client import OrchestratorLambdaClient
from backend.api.routes import create_quote, health, submit_quote_feedback
from backend.api.schemas import QuoteCreateRequest, QuoteFeedbackRequest


class FakeWorkflowClient:
    def __init__(self) -> None:
        self.event = None

    def invoke(self, event: dict[str, Any]) -> dict[str, Any]:
        self.event = event
        return {
            "quote_id": event["quote_id"],
            "status": "awaiting_approval",
            "proposal": {"summary": "sample"},
        }


class FakeLambdaSdkClient:
    def __init__(self) -> None:
        self.arguments = None

    def invoke(self, **kwargs: Any) -> dict[str, Any]:
        self.arguments = kwargs
        return {"Payload": io.BytesIO(b'{"quote_id":"quote-123","status":"awaiting_approval"}')}


class BackendApiTests(unittest.TestCase):
    def test_health_route(self) -> None:
        self.assertEqual(health(), {"status": "ok"})

    def test_quote_start_and_feedback_send_workflow_actions(self) -> None:
        workflow = FakeWorkflowClient()
        response = create_quote(QuoteCreateRequest(requirements="workstation"), workflow)
        self.assertEqual(response["status"], "awaiting_approval")
        self.assertEqual(workflow.event["action"], "start")
        self.assertEqual(workflow.event["requirements"], "workstation")

        feedback_response = submit_quote_feedback(
            "quote-123",
            QuoteFeedbackRequest(approved=False, feedback="add warranty"),
            workflow,
        )
        self.assertEqual(feedback_response["status"], "awaiting_approval")
        self.assertEqual(workflow.event["action"], "resume")
        self.assertEqual(workflow.event["quote_id"], "quote-123")

    def test_api_routes_are_registered(self) -> None:
        paths = app.openapi()["paths"]
        self.assertIn("/health", paths)
        self.assertIn("/quotes", paths)
        self.assertIn("/quotes/{quote_id}/feedback", paths)

    def test_api_client_invokes_the_orchestrator_with_json_event(self) -> None:
        sdk_client = FakeLambdaSdkClient()
        client = OrchestratorLambdaClient(
            client=sdk_client,
            function_name="orchestrator-test",
        )

        result = client.invoke({"action": "start", "quote_id": "quote-123"})

        self.assertEqual(result["status"], "awaiting_approval")
        self.assertEqual(sdk_client.arguments["FunctionName"], "orchestrator-test")
        self.assertEqual(
            json.loads(sdk_client.arguments["Payload"]),
            {"action": "start", "quote_id": "quote-123"},
        )


if __name__ == "__main__":
    unittest.main()
