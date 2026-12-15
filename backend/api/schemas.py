from typing import Any

from pydantic import BaseModel, Field


class QuoteCreateRequest(BaseModel):
    requirements: str = Field(min_length=1)


class QuoteFeedbackRequest(BaseModel):
    approved: bool
    feedback: str | None = None


class QuoteWorkflowResponse(BaseModel):
    quote_id: str
    status: str
    proposal: Any | None = None
    approval_message: str | None = None
    report: Any | None = None
