from typing import Any, Literal

from pydantic import BaseModel


class HostRequest(BaseModel):
    action: Literal["request_approval", "process_feedback"]
    quote_id: str | None = None
    proposal: Any | None = None
    approved: bool | None = None
    feedback: str | None = None
