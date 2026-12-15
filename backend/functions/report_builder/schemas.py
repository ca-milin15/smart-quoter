from typing import Any

from pydantic import BaseModel


class ReportRequest(BaseModel):
    quote_id: str
    proposal: Any
