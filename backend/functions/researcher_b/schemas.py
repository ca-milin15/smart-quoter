from pydantic import BaseModel, Field


class ResearchRequest(BaseModel):
    quote_id: str
    requirements: str = Field(min_length=1)
