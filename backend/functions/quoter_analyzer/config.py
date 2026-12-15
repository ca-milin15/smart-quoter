import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Quoter Analyzer"
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")


settings = Settings()
