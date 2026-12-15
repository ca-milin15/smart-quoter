from typing import Literal

from pydantic import BaseModel


class WorkflowRequest(BaseModel):
    action: Literal["start", "resume"]
    quote_id: str
    requirements: str | None = None
    approved: bool | None = None
    feedback: str | None = None
