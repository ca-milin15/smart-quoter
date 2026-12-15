import json
from datetime import datetime, timezone
from typing import Any, Protocol

import boto3

from backend.functions.researcher_orchestrator.config import settings


class QuoteStateStore(Protocol):
    def get(self, quote_id: str) -> dict[str, Any] | None: ...

    def save(self, state: dict[str, Any]) -> None: ...


class DynamoDBQuoteStateStore:
    def __init__(self, table: Any) -> None:
        self._table = table

    @classmethod
    def from_environment(cls) -> "DynamoDBQuoteStateStore":
        if not settings.quote_state_table:
            raise RuntimeError("QUOTE_STATE_TABLE must be configured.")
        return cls(boto3.resource("dynamodb").Table(settings.quote_state_table))

    def get(self, quote_id: str) -> dict[str, Any] | None:
        response = self._table.get_item(
            Key={"quote_id": quote_id},
            ConsistentRead=True,
        )
        item = response.get("Item")
        if item is None:
            return None
        return json.loads(item["state_json"])

    def save(self, state: dict[str, Any]) -> None:
        quote_id = state.get("quote_id")
        if not quote_id:
            raise ValueError("Quote state must include a quote_id.")
        self._table.put_item(
            Item={
                "quote_id": quote_id,
                "state_json": json.dumps(state),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        )
