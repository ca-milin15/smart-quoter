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
            return {"proposal": {"summary": "recommended offer"}}
        if function_name == "quoter_host":
            if payload.get("action") == "request_approval":
                return {
                    "status": "awaiting_approval",
                    "message": "Please review.",
                }
            return {
                "human_satisfied": payload.get("approved", False),
            }
        if function_name == "report_builder":
            return {"report_location": "s3://reports/quote-123.pdf"}
        raise AssertionError(f"Unexpected function call: {function_name}")


class FailingAnalyzerInvoker(FakeInvoker):
    def invoke(self, function_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        if function_name == "quoter_analyzer":
            raise RuntimeError("analyzer unavailable")
        return super().invoke(function_name, payload)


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
        self.assertEqual(
            {name for name, _ in self.invoker.calls[:2]},
            {"researcher_a", "researcher_b"},
        )
        self.assertEqual(
            [name for name, _ in self.invoker.calls[2:]],
            ["quoter_analyzer", "quoter_host"],
        )
        for _, payload in self.invoker.calls[:2]:
            self.assertEqual(
                payload,
                {"quote_id": "quote-123", "requirements": "workstation"},
            )
        self.assertEqual(
            self.invoker.calls[2][1]["researcher_proposals"],
            [{"offers": ["offer-a"]}, {"offers": ["offer-b"]}],
        )
        self.assertEqual(
            self.invoker.calls[3][1]["action"],
            "request_approval",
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
        self.assertEqual(
            [name for name, _ in self.invoker.calls[4:]],
            ["quoter_host", "report_builder"],
        )
        self.assertEqual(
            self.invoker.calls[4][1]["action"],
            "process_feedback",
        )
        self.assertTrue(self.invoker.calls[4][1]["approved"])
        self.assertEqual(
            self.invoker.calls[5][1],
            {"quote_id": "quote-123", "proposal": result["proposal"]},
        )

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
            self.invoker.calls[4][0],
            "quoter_host",
        )
        self.assertEqual(
            {name for name, _ in self.invoker.calls[5:7]},
            {"researcher_a", "researcher_b"},
        )
        self.assertEqual(
            [name for name, _ in self.invoker.calls[7:]],
            ["quoter_analyzer", "quoter_host"],
        )
        self.assertEqual(
            self.invoker.calls[4][1]["action"],
            "process_feedback",
        )
        for _, payload in self.invoker.calls[5:7]:
            self.assertEqual(
                payload,
                {
                    "quote_id": "quote-123",
                    "requirements": "workstation\n\nAdditional requirements: include a warranty",
                },
            )
        self.assertEqual(
            [name for name, _ in self.invoker.calls].count("researcher_a"), 2
        )

    def test_worker_invocation_failure_stops_the_workflow(self) -> None:
        invoker = FailingAnalyzerInvoker()
        workflow = WorkflowOrchestrator(invoker, self.store)

        with self.assertRaisesRegex(RuntimeError, "analyzer unavailable"):
            workflow.handle(
                {
                    "action": "start",
                    "quote_id": "quote-123",
                    "requirements": "workstation",
                }
            )

        self.assertNotIn(
            "quoter_host",
            [name for name, _ in invoker.calls],
        )
        self.assertEqual(self.store.get("quote-123")["status"], "researching")


if __name__ == "__main__":
    unittest.main()
