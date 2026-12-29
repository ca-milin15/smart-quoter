import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Quoter Host"
    local_mode: bool = os.getenv("SMART_QUOTER_LOCAL_MODE", "").lower() in {
        "1",
        "true",
        "yes",
    }
    hf_token: str | None = os.getenv("HF_TOKEN")
    hf_model: str = os.getenv("HF_MODEL", "openai/gpt-oss-20b")
    analyzer_function_name: str | None = os.getenv("QUOTER_ANALYZER_FUNCTION_NAME")
    report_builder_function_name: str | None = os.getenv(
        "REPORT_BUILDER_FUNCTION_NAME"
    )


settings = Settings()
