import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Quoter Analyzer"
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    host_function_name: str | None = os.getenv("QUOTER_HOST_FUNCTION_NAME")


settings = Settings()
