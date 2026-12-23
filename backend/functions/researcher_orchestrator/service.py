from typing import Any

from backend.functions.researcher_orchestrator.config import settings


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
