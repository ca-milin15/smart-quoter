import unittest
from typing import Any

from backend.functions.researcher_orchestrator.workflow import WorkflowOrchestrator


class MemoryStateStore:
    def __init__(self) -> None:
        self.states: dict[str, dict[str, Any]] = {}

    def get(self, quote_id: str) -> dict[str, Any] | None:
        return self.states.get(quote_id)

    def save(self, state: dict[str, Any]) -> None:
        self.states[state["quote_id"]] = dict(state)


class FakeInvoker:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def invoke(self, function_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        self.calls.append((function_name, payload))
        if function_name == "researcher_a":
            return {"offers": ["offer-a"]}
        if function_name == "researcher_b":
            return {"offers": ["offer-b"]}
        if function_name == "quoter_analyzer":
            return {
                "proposal": {"summary": "recommended offer"},
                "status": "awaiting_approval",
                "message": "Please review.",
            }
        if function_name == "quoter_host":
            if payload.get("action") == "request_approval":
                return {
                    "status": "awaiting_approval",
                    "message": "Please review.",
                }
            if payload.get("approved"):
                return {
                    "human_satisfied": True,
                    "report": {"report_location": "s3://reports/quote-123.pdf"},
                }
            return {
                "human_satisfied": payload.get("approved", False),
            }
        if function_name == "report_builder":
            return {"report_location": "s3://reports/quote-123.pdf"}
        raise AssertionError(f"Unexpected function call: {function_name}")


class WorkflowOrchestratorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.invoker = FakeInvoker()
        self.store = MemoryStateStore()
        self.workflow = WorkflowOrchestrator(self.invoker, self.store)

    def test_start_dispatches_parallel_research_then_waits_for_approval(self) -> None:
        result = self.workflow.handle(
            {
                "action": "start",
                "quote_id": "quote-123",
                "requirements": "workstation",
            }
        )

        self.assertEqual(result["status"], "awaiting_approval")
        self.assertEqual(len(result["researcher_proposals"]), 2)
        self.assertEqual(
            [name for name, _ in self.invoker.calls].count("researcher_a"), 1
        )
        self.assertEqual(
            [name for name, _ in self.invoker.calls].count("researcher_b"), 1
        )
        self.assertEqual(self.store.get("quote-123")["status"], "awaiting_approval")

    def test_approval_builds_report_and_persists_completed_state(self) -> None:
        self.workflow.handle(
            {
                "action": "start",
                "quote_id": "quote-123",
                "requirements": "workstation",
            }
        )

        result = self.workflow.handle(
            {"action": "resume", "quote_id": "quote-123", "approved": True}
        )

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["report"]["report_location"], "s3://reports/quote-123.pdf")
        self.assertEqual(self.store.get("quote-123")["status"], "completed")

    def test_feedback_restarts_research_with_additional_requirements(self) -> None:
        self.workflow.handle(
            {
                "action": "start",
                "quote_id": "quote-123",
                "requirements": "workstation",
            }
        )

        result = self.workflow.handle(
            {
                "action": "resume",
                "quote_id": "quote-123",
                "approved": False,
                "feedback": "include a warranty",
            }
        )

        self.assertEqual(result["status"], "awaiting_approval")
        self.assertIn("include a warranty", result["requirements"])
        self.assertEqual(
            [name for name, _ in self.invoker.calls].count("researcher_a"), 2
        )


if __name__ == "__main__":
    unittest.main()
