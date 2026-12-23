import unittest
from types import SimpleNamespace
from unittest.mock import patch

import backend.functions.researcher_orchestrator.state_store as state_store
from backend.functions.researcher_orchestrator.state_store import (
    PostgresQuoteStateStore,
)


class FakeDatabase:
    def __init__(self) -> None:
        self.states: dict[str, str] = {}
        self.queries: list[str] = []

    def connect(self) -> "FakeConnection":
        return FakeConnection(self)


class FakeConnection:
    def __init__(self, database: FakeDatabase) -> None:
        self._database = database

    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def cursor(self) -> "FakeCursor":
        return FakeCursor(self._database)


class FakeCursor:
    def __init__(self, database: FakeDatabase) -> None:
        self._database = database
        self._row: tuple[str] | None = None

    def __enter__(self) -> "FakeCursor":
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def execute(self, query: str, parameters: tuple[str, ...] | None = None) -> None:
        self._database.queries.append(query)
        if query.lstrip().startswith("INSERT"):
            assert parameters is not None
            self._database.states[parameters[0]] = parameters[1]
        elif query.lstrip().startswith("SELECT"):
            assert parameters is not None
            state_json = self._database.states.get(parameters[0])
            if state_json is not None:
                self._row = (state_json,)

    def fetchone(self) -> tuple[str] | None:
        return self._row


class PostgresQuoteStateStoreTests(unittest.TestCase):
    def test_round_trips_quote_state(self) -> None:
        database = FakeDatabase()
        store = PostgresQuoteStateStore(database.connect)
        state = {
            "quote_id": "quote-123",
            "status": "awaiting_approval",
            "proposal": {"summary": "Sample proposal"},
        }

        store.save(state)

        self.assertEqual(store.get("quote-123"), state)
        self.assertIn("ON CONFLICT", database.queries[1])

    def test_rejects_state_without_quote_id(self) -> None:
        store = PostgresQuoteStateStore(FakeDatabase().connect)
        with self.assertRaises(ValueError):
            store.save({"status": "researching"})

    def test_returns_none_for_unknown_quote(self) -> None:
        database = FakeDatabase()
        store = PostgresQuoteStateStore(database.connect)
        store.save({"quote_id": "quote-123", "status": "researching"})

        self.assertIsNone(store.get("missing"))

    def test_reads_credentials_from_configured_secrets_manager_secret(self) -> None:
        configured_settings = SimpleNamespace(
            postgres_host="db.internal",
            postgres_port=5432,
            postgres_database="smartquoter",
            postgres_secret_arn="arn:aws:secretsmanager:region:account:secret:db",
        )
        with (
            patch.object(state_store, "settings", configured_settings),
            patch.object(state_store.boto3, "client") as client_factory,
        ):
            client_factory.return_value.get_secret_value.return_value = {
                "SecretString": '{"username":"app_user","password":"generated"}'
            }

            store = PostgresQuoteStateStore.from_environment()

        self.assertIsInstance(store, PostgresQuoteStateStore)
        client_factory.assert_called_once_with("secretsmanager")
        client_factory.return_value.get_secret_value.assert_called_once_with(
            SecretId=configured_settings.postgres_secret_arn
        )


if __name__ == "__main__":
    unittest.main()
