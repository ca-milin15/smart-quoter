import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter API"
    orchestrator_function_name: str | None = os.getenv(
        "RESEARCHER_ORCHESTRATOR_FUNCTION_NAME"
    )


settings = Settings()
