import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Report Builder"
    report_bucket: str | None = os.getenv("REPORT_BUCKET")


settings = Settings()
