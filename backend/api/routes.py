from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status

from backend.api.dependencies import get_workflow_client
from backend.api.lambda_client import OrchestratorLambdaClient
from backend.api.schemas import (
    QuoteCreateRequest,
    QuoteFeedbackRequest,
    QuoteWorkflowResponse,
)

router = APIRouter()


@router.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post(
    "/quotes",
    response_model=QuoteWorkflowResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["quotes"],
)
def create_quote(
    request: QuoteCreateRequest,
    workflow: OrchestratorLambdaClient = Depends(get_workflow_client),
) -> dict[str, object]:
    return workflow.invoke(
        {
            "action": "start",
            "quote_id": str(uuid4()),
            "requirements": request.requirements,
        }
    )


@router.post(
    "/quotes/{quote_id}/feedback",
    response_model=QuoteWorkflowResponse,
    tags=["quotes"],
)
def submit_quote_feedback(
    quote_id: str,
    request: QuoteFeedbackRequest,
    workflow: OrchestratorLambdaClient = Depends(get_workflow_client),
) -> dict[str, object]:
    if not request.approved and not (request.feedback and request.feedback.strip()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="feedback is required when approved is false.",
        )
    return workflow.invoke(
        {
            "action": "resume",
            "quote_id": quote_id,
            "approved": request.approved,
            "feedback": request.feedback,
        }
    )
