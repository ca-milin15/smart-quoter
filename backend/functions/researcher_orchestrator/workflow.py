from concurrent.futures import ThreadPoolExecutor
from typing import Any, Protocol

from backend.functions.researcher_orchestrator.state_store import QuoteStateStore


class FunctionInvoker(Protocol):
    def invoke(self, function_name: str, payload: dict[str, Any]) -> dict[str, Any]: ...


class WorkflowError(RuntimeError):
    pass


class QuoteNotFoundError(WorkflowError):
    pass


class WorkflowInputError(WorkflowError):
    pass


class WorkflowStateError(WorkflowError):
    pass


class InvalidWorkerResponseError(WorkflowError):
    pass


class WorkflowOrchestrator:
    def __init__(self, invoker: FunctionInvoker, state_store: QuoteStateStore) -> None:
        self._invoker = invoker
        self._state_store = state_store

    def handle(self, event: dict[str, Any]) -> dict[str, Any]:
        action = event.get("action")
        if action == "start":
            return self._start_quote(event)
        if action == "resume":
            return self._resume_quote(event)
        raise WorkflowInputError("Action must be 'start' or 'resume'.")

    def _start_quote(self, event: dict[str, Any]) -> dict[str, Any]:
        quote_id = event.get("quote_id")
        requirements = event.get("requirements")
        if not isinstance(quote_id, str) or not quote_id.strip():
            raise WorkflowInputError("quote_id is required.")
        if not isinstance(requirements, str) or not requirements.strip():
            raise WorkflowInputError("requirements must not be empty.")

        state: dict[str, Any] = {
            "quote_id": quote_id,
            "requirements": requirements.strip(),
            "status": "researching",
            "researcher_proposals": [],
        }
        self._state_store.save(state)
        return self._research_and_request_approval(state)

    def _resume_quote(self, event: dict[str, Any]) -> dict[str, Any]:
        quote_id = event.get("quote_id")
        approved = event.get("approved")
        feedback = event.get("feedback")
        if not isinstance(quote_id, str) or not quote_id.strip():
            raise WorkflowInputError("quote_id is required.")
        if not isinstance(approved, bool):
            raise WorkflowInputError("approved must be a boolean.")
        if not approved and (not isinstance(feedback, str) or not feedback.strip()):
            raise WorkflowInputError("feedback is required when the quote is not approved.")

        state = self._state_store.get(quote_id)
        if state is None:
            raise QuoteNotFoundError(f"Quote '{quote_id}' was not found.")
        if state.get("status") != "awaiting_approval":
            raise WorkflowStateError(
                f"Quote '{quote_id}' is not waiting for human approval."
            )

        host_result = self._invoker.invoke(
            "quoter_host",
            {
                "action": "process_feedback",
                "approved": approved,
                "feedback": feedback,
                "proposal": state["proposal"],
            },
        )
        if host_result.get("human_satisfied") is not approved:
            raise InvalidWorkerResponseError(
                "quoter_host response did not match the approval decision."
            )

        if approved:
            state["status"] = "building_report"
            self._state_store.save(state)
            report = self._invoker.invoke(
                "report_builder",
                {"quote_id": quote_id, "proposal": state["proposal"]},
            )
            state.update({"status": "completed", "report": report})
            self._state_store.save(state)
            return state

        state["human_feedback"] = feedback.strip()
        state["requirements"] = (
            f"{state['requirements']}\n\nAdditional requirements: {feedback.strip()}"
        )
        state["status"] = "researching"
        self._state_store.save(state)
        return self._research_and_request_approval(state)

    def _research_and_request_approval(
        self, state: dict[str, Any]
    ) -> dict[str, Any]:
        shared_payload = {
            "quote_id": state["quote_id"],
            "requirements": state["requirements"],
        }
        with ThreadPoolExecutor(max_workers=2) as executor:
            researcher_a = executor.submit(
                self._invoker.invoke, "researcher_a", shared_payload
            )
            researcher_b = executor.submit(
                self._invoker.invoke, "researcher_b", shared_payload
            )
            proposals = [researcher_a.result(), researcher_b.result()]

        analyzed = self._invoker.invoke(
            "quoter_analyzer",
            {
                "quote_id": state["quote_id"],
                "requirements": state["requirements"],
                "researcher_proposals": proposals,
            },
        )
        if "proposal" not in analyzed:
            raise InvalidWorkerResponseError(
                "quoter_analyzer response must include a proposal."
            )

        host_result = self._invoker.invoke(
            "quoter_host",
            {
                "action": "request_approval",
                "quote_id": state["quote_id"],
                "proposal": analyzed["proposal"],
            },
        )
        approval_message = host_result.get("message")
        if (
            host_result.get("status") != "awaiting_approval"
            or not isinstance(approval_message, str)
            or not approval_message.strip()
        ):
            raise InvalidWorkerResponseError(
                "quoter_host must return an approval status and message."
            )
        state.update(
            {
                "researcher_proposals": proposals,
                "proposal": analyzed["proposal"],
                "approval_message": approval_message,
                "status": "awaiting_approval",
            }
        )
        self._state_store.save(state)
        return state
