from typing import Any

from backend.functions.researcher_orchestrator.lambda_invoker import LambdaInvoker
from backend.functions.researcher_orchestrator.state_store import (
    DynamoDBQuoteStateStore,
)
from backend.functions.researcher_orchestrator.workflow import WorkflowOrchestrator


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    workflow = WorkflowOrchestrator(
        invoker=LambdaInvoker(),
        state_store=DynamoDBQuoteStateStore.from_environment(),
    )
    return workflow.handle(event)
