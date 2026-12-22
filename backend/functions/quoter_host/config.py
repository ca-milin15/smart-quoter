import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Quoter Host"
    report_builder_function_name: str | None = os.getenv(
        "REPORT_BUILDER_FUNCTION_NAME"
    )


settings = Settings()
