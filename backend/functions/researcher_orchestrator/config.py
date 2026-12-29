import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Researcher Orchestrator"
    local_mode: bool = os.getenv("SMART_QUOTER_LOCAL_MODE", "").lower() in {
        "1",
        "true",
        "yes",
    }
    local_state_path: str = os.getenv(
        "SMART_QUOTER_STATE_PATH", "backend/local-state/quote-state.sqlite3"
    )
    hf_token: str | None = os.getenv("HF_TOKEN")
    hf_model: str = os.getenv("HF_MODEL", "openai/gpt-oss-20b")
    postgres_host: str | None = os.getenv("POSTGRES_HOST")
    postgres_port: int = int(os.getenv("POSTGRES_PORT", "5432"))
    postgres_database: str | None = os.getenv("POSTGRES_DB")
    postgres_secret_arn: str | None = os.getenv("POSTGRES_SECRET_ARN")
    researcher_a_function: str | None = os.getenv("RESEARCHER_A_FUNCTION_NAME")
    researcher_b_function: str | None = os.getenv("RESEARCHER_B_FUNCTION_NAME")
    analyzer_function: str | None = os.getenv("QUOTER_ANALYZER_FUNCTION_NAME")
    host_function: str | None = os.getenv("QUOTER_HOST_FUNCTION_NAME")


settings = Settings()
