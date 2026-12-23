from typing import Any

from backend.functions.report_builder.config import settings
from backend.functions.report_builder.file_tool import build_report_file
from backend.functions.report_builder.schemas import ReportRequest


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
    request = ReportRequest(**event)
    report_text = HuggingFaceService().generate(
        "Draft a concise equipment quote report using the proposal below. "
        "Use factual language and do not add unsupported details.\n\n"
        f"{request.proposal}"
    )
    report_location = build_report_file(
        {"proposal": request.proposal, "report_text": report_text},
        request.quote_id,
    )
    return {"report_location": report_location}
