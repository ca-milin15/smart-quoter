import json
import unittest

from backend.api.dependencies import get_workflow_client
from backend.api.app import app as api_app
from backend.api.lambda_handler import handler as api_lambda_handler
from backend.functions.quoter_analyzer.app import app as analyzer_app
from backend.functions.quoter_host.app import app as host_app
from backend.functions.quoter_host.lambda_handler import handler as host_lambda_handler
from backend.functions.report_builder.app import app as report_app
from backend.functions.researcher_a.lambda_handler import (
    handler as researcher_a_lambda_handler,
)
from backend.functions.researcher_a.app import app as researcher_a_app
from backend.functions.researcher_b.app import app as researcher_b_app
from backend.functions.researcher_orchestrator.app import app as orchestrator_app


WORKER_APPS = (
    analyzer_app,
    host_app,
    report_app,
    researcher_a_app,
    researcher_b_app,
    orchestrator_app,
)


def api_gateway_event(method: str, path: str, body: dict | None = None) -> dict:
    return {
        "version": "2.0",
        "routeKey": f"{method} {path}",
        "rawPath": path,
        "rawQueryString": "",
        "headers": {
            "host": "localhost",
            "x-forwarded-proto": "https",
            "content-type": "application/json",
        },
        "requestContext": {
            "http": {
                "method": method,
                "path": path,
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "unit-test",
            }
        },
        "body": json.dumps(body) if body is not None else None,
        "isBase64Encoded": False,
    }


class ProjectAppTests(unittest.TestCase):
    def test_api_and_each_worker_have_fastapi_routes(self) -> None:
        self.assertIn("/health", api_app.openapi()["paths"])
        for worker_app in WORKER_APPS:
            with self.subTest(app=worker_app.title):
                paths = worker_app.openapi()["paths"]
                self.assertIn("/health", paths)
                self.assertIn("/invoke", paths)

    def test_api_and_worker_handlers_accept_api_gateway_events(self) -> None:
        event = api_gateway_event("GET", "/health")

        api_response = api_lambda_handler(event, {})
        worker_response = host_lambda_handler(event, {})

        self.assertEqual(api_response["statusCode"], 200)
        self.assertEqual(json.loads(api_response["body"]), {"status": "ok"})
        self.assertEqual(worker_response["statusCode"], 200)
        self.assertEqual(
            json.loads(worker_response["body"]),
            {"status": "ok", "function": "quoter_host"},
        )

    def test_api_gateway_quote_start_reaches_orchestrator_client(self) -> None:
        class FakeWorkflowClient:
            def invoke(self, event: dict) -> dict:
                return {
                    "quote_id": event["quote_id"],
                    "status": "awaiting_approval",
                    "proposal": {"summary": "sample"},
                    "approval_message": "Please review.",
                }

        api_app.dependency_overrides[get_workflow_client] = (
            lambda: FakeWorkflowClient()
        )
        try:
            response = api_lambda_handler(
                api_gateway_event(
                    "POST",
                    "/quotes",
                    {"requirements": "workstation"},
                ),
                {},
            )
        finally:
            api_app.dependency_overrides.clear()

        self.assertEqual(response["statusCode"], 202)
        self.assertEqual(json.loads(response["body"])["status"], "awaiting_approval")

    def test_worker_handler_accepts_direct_lambda_events(self) -> None:
        response = host_lambda_handler(
            {"action": "process_feedback", "approved": True},
            {},
        )
        self.assertEqual(response, {"human_satisfied": True})

    def test_worker_handler_accepts_http_and_reports_unimplemented_provider(self) -> None:
        response = researcher_a_lambda_handler(
            api_gateway_event(
                "POST",
                "/invoke",
                {"quote_id": "quote-123", "requirements": "workstation"},
            ),
            {},
        )
        self.assertEqual(response["statusCode"], 501)


if __name__ == "__main__":
    unittest.main()
