import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Researcher B"
    anthropic_api_key: str | None = os.getenv("ANTHROPIC_API_KEY")
    serper_api_key: str | None = os.getenv("SERPER_API_KEY")


settings = Settings()
