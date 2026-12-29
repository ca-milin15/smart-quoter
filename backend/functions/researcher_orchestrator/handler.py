from typing import Any

from backend.functions.researcher_orchestrator.config import settings
from backend.functions.researcher_orchestrator.lambda_invoker import LambdaInvoker
from backend.functions.researcher_orchestrator.state_store import (
    PostgresQuoteStateStore,
    SQLiteQuoteStateStore,
)
from backend.functions.researcher_orchestrator.workflow import WorkflowOrchestrator


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    state_store = (
        SQLiteQuoteStateStore.from_environment()
        if settings.local_mode
        else PostgresQuoteStateStore.from_environment()
    )
    workflow = WorkflowOrchestrator(
        invoker=LambdaInvoker(),
        state_store=state_store,
    )
    return workflow.handle(event)
