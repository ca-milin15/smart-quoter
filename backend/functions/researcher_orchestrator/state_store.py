import json
import sqlite3
from contextlib import closing
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

import boto3

from backend.functions.researcher_orchestrator.config import settings


class QuoteStateStore(Protocol):
    def get(self, quote_id: str) -> dict[str, Any] | None: ...

    def save(self, state: dict[str, Any]) -> None: ...


class PostgresQuoteStateStore:
    def __init__(self, connection_factory: Callable[[], Any]) -> None:
        self._connection_factory = connection_factory

    @classmethod
    def from_environment(cls) -> "PostgresQuoteStateStore":
        if not settings.postgres_host:
            raise RuntimeError("POSTGRES_HOST must be configured.")
        if not settings.postgres_database:
            raise RuntimeError("POSTGRES_DB must be configured.")
        if not settings.postgres_secret_arn:
            raise RuntimeError("POSTGRES_SECRET_ARN must be configured.")
        if not 1 <= settings.postgres_port <= 65535:
            raise RuntimeError("POSTGRES_PORT must be between 1 and 65535.")

        secret_response = boto3.client("secretsmanager").get_secret_value(
            SecretId=settings.postgres_secret_arn
        )
        secret_string = secret_response.get("SecretString")
        if not isinstance(secret_string, str):
            raise RuntimeError("The PostgreSQL secret must contain a SecretString.")
        credentials = json.loads(secret_string)
        if not isinstance(credentials, dict):
            raise RuntimeError("The PostgreSQL secret must be a JSON object.")
        username = credentials.get("username")
        password = credentials.get("password")
        if not isinstance(username, str) or not username:
            raise RuntimeError("The PostgreSQL secret must contain a username.")
        if not isinstance(password, str) or not password:
            raise RuntimeError("The PostgreSQL secret must contain a password.")

        connection_parameters = {
            "host": settings.postgres_host,
            "port": settings.postgres_port,
            "dbname": settings.postgres_database,
            "user": username,
            "password": password,
            "connect_timeout": 10,
            "sslmode": "require",
        }

        def connect() -> Any:
            import psycopg

            return psycopg.connect(**connection_parameters)

        return cls(connect)

    def get(self, quote_id: str) -> dict[str, Any] | None:
        with self._connection_factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS quote_state (
                        quote_id TEXT PRIMARY KEY,
                        state_json JSONB NOT NULL,
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                cursor.execute(
                    "SELECT state_json FROM quote_state WHERE quote_id = %s",
                    (quote_id,),
                )
                row = cursor.fetchone()

        if row is None:
            return None
        state = row[0]
        if isinstance(state, str):
            state = json.loads(state)
        if not isinstance(state, dict):
            raise RuntimeError("Stored quote state must be a JSON object.")
        return state

    def save(self, state: dict[str, Any]) -> None:
        quote_id = state.get("quote_id")
        if not isinstance(quote_id, str) or not quote_id:
            raise ValueError("Quote state must include a quote_id.")

        with self._connection_factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS quote_state (
                        quote_id TEXT PRIMARY KEY,
                        state_json JSONB NOT NULL,
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                cursor.execute(
                    """
                    INSERT INTO quote_state (quote_id, state_json, updated_at)
                    VALUES (%s, %s::jsonb, CURRENT_TIMESTAMP)
                    ON CONFLICT (quote_id) DO UPDATE
                    SET state_json = EXCLUDED.state_json,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (quote_id, json.dumps(state)),
                )


class SQLiteQuoteStateStore:
    def __init__(self, database_path: str | Path) -> None:
        self._database_path = Path(database_path)

    @classmethod
    def from_environment(cls) -> "SQLiteQuoteStateStore":
        return cls(settings.local_state_path)

    def _connect(self) -> sqlite3.Connection:
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._database_path, timeout=10)
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS quote_state (
                quote_id TEXT PRIMARY KEY,
                state_json TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        return connection

    def get(self, quote_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as connection:
            with connection:
                row = connection.execute(
                    "SELECT state_json FROM quote_state WHERE quote_id = ?",
                    (quote_id,),
                ).fetchone()
        if row is None:
            return None
        state = json.loads(row[0])
        if not isinstance(state, dict):
            raise RuntimeError("Stored quote state must be a JSON object.")
        return state

    def save(self, state: dict[str, Any]) -> None:
        quote_id = state.get("quote_id")
        if not isinstance(quote_id, str) or not quote_id:
            raise ValueError("Quote state must include a quote_id.")
        with closing(self._connect()) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT INTO quote_state (quote_id, state_json, updated_at)
                    VALUES (?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT (quote_id) DO UPDATE
                    SET state_json = excluded.state_json,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (quote_id, json.dumps(state)),
                )
