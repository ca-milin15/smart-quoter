import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter API"
    local_mode: bool = os.getenv("SMART_QUOTER_LOCAL_MODE", "").lower() in {
        "1",
        "true",
        "yes",
    }
    orchestrator_function_name: str | None = os.getenv(
        "RESEARCHER_ORCHESTRATOR_FUNCTION_NAME"
    )
    orchestrator_local_url: str = os.getenv(
        "RESEARCHER_ORCHESTRATOR_LOCAL_URL", "http://127.0.0.1:8001"
    )
    local_cors_origins: tuple[str, ...] = (
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    )


settings = Settings()
