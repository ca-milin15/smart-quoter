import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Researcher Orchestrator"
    quote_state_table: str | None = os.getenv("QUOTE_STATE_TABLE")
    researcher_a_function: str | None = os.getenv("RESEARCHER_A_FUNCTION_NAME")
    researcher_b_function: str | None = os.getenv("RESEARCHER_B_FUNCTION_NAME")
    analyzer_function: str | None = os.getenv("QUOTER_ANALYZER_FUNCTION_NAME")


settings = Settings()
