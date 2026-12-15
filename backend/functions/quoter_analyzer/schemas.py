from typing import Any

from pydantic import BaseModel, Field


class AnalysisRequest(BaseModel):
    quote_id: str
    requirements: str = Field(min_length=1)
    researcher_proposals: list[dict[str, Any]]
