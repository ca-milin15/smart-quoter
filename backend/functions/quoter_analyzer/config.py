import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Quoter Analyzer"
    local_mode: bool = os.getenv("SMART_QUOTER_LOCAL_MODE", "").lower() in {
        "1",
        "true",
        "yes",
    }
    hf_token: str | None = os.getenv("HF_TOKEN")
    hf_model: str = os.getenv("HF_MODEL", "openai/gpt-oss-20b")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    host_function_name: str | None = os.getenv("QUOTER_HOST_FUNCTION_NAME")


settings = Settings()
