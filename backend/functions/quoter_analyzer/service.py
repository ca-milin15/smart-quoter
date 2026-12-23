from typing import Any

from backend.functions.quoter_analyzer.config import settings
from backend.functions.quoter_analyzer.schemas import AnalysisRequest


class HuggingFaceService:
    def __init__(
        self,
        client: Any | None = None,
        token: str | None = None,
        model: str | None = None,
    ) -> None:
        self._token = token if token is not None else settings.hf_token
        self._model = model or settings.hf_model
        self._client = client

    def generate(self, prompt: str) -> str:
        if not self._token:
            raise NotImplementedError(
                "Configure HF_TOKEN to use Hugging Face Inference."
            )
        if self._client is None:
            from huggingface_hub import InferenceClient

            self._client = InferenceClient(model=self._model, token=self._token)
        client = self._client
        response = client.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=512,
        )
        content = response.choices[0].message.content
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Hugging Face returned an empty model response.")
        return content.strip()


def process(event: dict[str, Any]) -> dict[str, Any]:
    if event.get("action") == "validate_research":
        request = AnalysisRequest(**event)
        validation = HuggingFaceService().generate(
            "Check whether these research findings are relevant to the equipment "
            "requirements and call out unsupported claims. Return a concise review.\n\n"
            f"Requirements:\n{request.requirements}\n\n"
            f"Findings:\n{request.researcher_proposals}"
        )
        return {"quote_id": request.quote_id, "research_validation": validation}

    if event.get("action") == "process_feedback":
        feedback = event.get("feedback")
        if not isinstance(feedback, str) or not feedback.strip():
            raise ValueError("feedback is required.")
        feedback_analysis = HuggingFaceService().generate(
            "Summarize this human feedback as concrete changes to an equipment quote. "
            "Do not invent requirements.\n\n"
            f"{feedback}"
        )
        return {
            "quote_id": event.get("quote_id"),
            "feedback_analysis": feedback_analysis,
        }

    request = AnalysisRequest(**event)
    recommendation = HuggingFaceService().generate(
        "Compare the equipment offers against the requirements. Recommend the best "
        "fit, explain trade-offs, and identify missing or unverifiable facts.\n\n"
        f"Requirements:\n{request.requirements}\n\n"
        f"Offers:\n{request.researcher_proposals}"
    )
    return {
        "quote_id": request.quote_id,
        "proposal": {
            "recommendation": recommendation,
            "researcher_proposals": request.researcher_proposals,
        },
    }
