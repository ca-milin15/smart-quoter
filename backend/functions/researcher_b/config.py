import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Researcher B"
    local_mode: bool = os.getenv("SMART_QUOTER_LOCAL_MODE", "").lower() in {
        "1",
        "true",
        "yes",
    }
    hf_token: str | None = os.getenv("HF_TOKEN")
    hf_model: str = os.getenv("HF_MODEL", "openai/gpt-oss-20b")
    analyzer_function_name: str | None = os.getenv("QUOTER_ANALYZER_FUNCTION_NAME")
    anthropic_api_key: str | None = os.getenv("ANTHROPIC_API_KEY")
    serper_api_key: str | None = os.getenv("SERPER_API_KEY")


settings = Settings()
