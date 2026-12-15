import json
import unittest

from backend.functions.researcher_orchestrator.state_store import (
    DynamoDBQuoteStateStore,
)


class FakeTable:
    def __init__(self) -> None:
        self.item = None

    def put_item(self, *, Item: dict) -> dict:
        self.item = Item
        return {}

    def get_item(self, *, Key: dict, ConsistentRead: bool) -> dict:
        assert ConsistentRead is True
        if self.item and self.item["quote_id"] == Key["quote_id"]:
            return {"Item": self.item}
        return {}


class DynamoDBQuoteStateStoreTests(unittest.TestCase):
    def test_round_trips_quote_state(self) -> None:
        table = FakeTable()
        store = DynamoDBQuoteStateStore(table)
        state = {
            "quote_id": "quote-123",
            "status": "awaiting_approval",
            "proposal": {"summary": "Sample proposal"},
        }

        store.save(state)

        self.assertEqual(store.get("quote-123"), state)
        self.assertEqual(json.loads(table.item["state_json"]), state)

    def test_rejects_state_without_quote_id(self) -> None:
        store = DynamoDBQuoteStateStore(FakeTable())
        with self.assertRaises(ValueError):
            store.save({"status": "researching"})


if __name__ == "__main__":
    unittest.main()
