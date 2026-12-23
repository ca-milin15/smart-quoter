from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class AnalysisRequest(BaseModel):
    action: Literal["validate_research", "process_feedback"] | None = None
    quote_id: str | None = None
    requirements: str | None = Field(default=None, min_length=1)
    researcher_proposals: list[dict[str, Any]] | None = None
    feedback: str | None = None
    proposal: Any | None = None

    @model_validator(mode="after")
    def validate_action_inputs(self) -> "AnalysisRequest":
        if self.action == "validate_research":
            if not self.quote_id:
                raise ValueError("quote_id is required.")
            if not self.requirements or not self.requirements.strip():
                raise ValueError("requirements must not be empty.")
            if self.researcher_proposals is None:
                raise ValueError("researcher_proposals is required.")
        elif self.action == "process_feedback":
            if not self.feedback or not self.feedback.strip():
                raise ValueError("feedback is required.")
        elif (
            not self.quote_id
            or not self.requirements
            or not self.requirements.strip()
            or self.researcher_proposals is None
        ):
            raise ValueError(
                "quote_id, requirements, and researcher_proposals are required "
                "for analysis."
            )
        return self
