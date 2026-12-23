from typing import Any

from backend.functions.researcher_b.config import settings
from backend.functions.researcher_b.lambda_invoker import LambdaInvoker
from backend.functions.researcher_b.schemas import ResearchRequest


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
    request = ResearchRequest(**event)
    research = HuggingFaceService().generate(
        "Find potential vendor offers for the following equipment requirements. "
        "Clearly state any assumptions and do not invent vendor URLs or prices.\n\n"
        f"{request.requirements}"
    )
    validation = LambdaInvoker().invoke(
        settings.analyzer_function_name,
        {
            "action": "validate_research",
            "quote_id": request.quote_id,
            "requirements": request.requirements,
            "researcher_proposals": [{"research": research}],
        },
    )
    return {
        "quote_id": request.quote_id,
        "provider": settings.hf_model,
        "offers": [{"research": research}],
        "analysis_validation": validation,
    }
