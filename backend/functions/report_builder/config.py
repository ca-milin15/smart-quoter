import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Report Builder"
    local_mode: bool = os.getenv("SMART_QUOTER_LOCAL_MODE", "").lower() in {
        "1",
        "true",
        "yes",
    }
    local_report_directory: str = os.getenv(
        "SMART_QUOTER_REPORT_DIR", "backend/local-reports"
    )
    hf_token: str | None = os.getenv("HF_TOKEN")
    hf_model: str = os.getenv("HF_MODEL", "openai/gpt-oss-20b")
    report_bucket: str | None = os.getenv("REPORT_BUCKET")


settings = Settings()
