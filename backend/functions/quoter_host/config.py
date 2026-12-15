from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "SmartQuoter Quoter Host"


settings = Settings()
