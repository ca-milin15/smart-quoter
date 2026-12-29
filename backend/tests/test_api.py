import unittest
import io
import json
from typing import Any

from fastapi.testclient import TestClient

from backend.api.app import app, create_app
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

    def test_local_cors_allows_configured_frontend_origins_and_preflight(self) -> None:
        local_app = create_app(local_mode=True)
        client = TestClient(local_app)

        for origin in (
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ):
            response = client.options(
                "/quotes",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "content-type",
                },
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                response.headers["access-control-allow-origin"],
                origin,
            )
            allowed_methods = set(
                response.headers["access-control-allow-methods"].split(", ")
            )
            self.assertEqual(allowed_methods, {"GET", "POST", "OPTIONS"})
            self.assertIn(
                "content-type",
                response.headers["access-control-allow-headers"].lower(),
            )
            actual_request = client.get("/health", headers={"Origin": origin})
            self.assertEqual(actual_request.status_code, 200)
            self.assertEqual(
                actual_request.headers["access-control-allow-origin"],
                origin,
            )

    def test_production_app_does_not_enable_cors(self) -> None:
        response = TestClient(create_app(local_mode=False)).options(
            "/quotes",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
            },
        )
        self.assertNotIn("access-control-allow-origin", response.headers)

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
