import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Researcher Orchestrator"
    postgres_host: str | None = os.getenv("POSTGRES_HOST")
    postgres_port: int = int(os.getenv("POSTGRES_PORT", "5432"))
    postgres_database: str | None = os.getenv("POSTGRES_DB")
    postgres_secret_arn: str | None = os.getenv("POSTGRES_SECRET_ARN")
    researcher_a_function: str | None = os.getenv("RESEARCHER_A_FUNCTION_NAME")
    researcher_b_function: str | None = os.getenv("RESEARCHER_B_FUNCTION_NAME")
    analyzer_function: str | None = os.getenv("QUOTER_ANALYZER_FUNCTION_NAME")
    host_function: str | None = os.getenv("QUOTER_HOST_FUNCTION_NAME")


settings = Settings()
