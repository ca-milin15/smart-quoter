import io
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError

from backend.api.lambda_client import LambdaInvocationError, OrchestratorLambdaClient
from backend.functions.researcher_orchestrator.lambda_invoker import LambdaInvoker
from backend.functions.researcher_orchestrator.state_store import SQLiteQuoteStateStore
from backend.functions.report_builder.file_tool import build_report_file


class FakeHttpResponse:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def __enter__(self) -> "FakeHttpResponse":
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self) -> bytes:
        return self._body


class LocalModeTests(unittest.TestCase):
    def test_api_invokes_local_orchestrator_http_endpoint(self) -> None:
        with (
            patch(
                "backend.api.lambda_client.settings",
                SimpleNamespace(orchestrator_local_url="http://127.0.0.1:8001"),
            ),
            patch(
                "backend.api.lambda_client.urlopen",
                return_value=FakeHttpResponse(b'{"status":"awaiting_approval"}'),
            ) as urlopen,
        ):
            result = OrchestratorLambdaClient(local_mode=True).invoke(
                {"action": "start", "quote_id": "quote-123"}
            )

        self.assertEqual(result, {"status": "awaiting_approval"})
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:8001/invoke")
        self.assertEqual(
            json.loads(request.data),
            {"action": "start", "quote_id": "quote-123"},
        )

    def test_api_preserves_local_orchestrator_http_error_mapping(self) -> None:
        body = b'{"detail":"Quote is already completed."}'
        error = HTTPError(
            "http://127.0.0.1:8001/invoke",
            409,
            "Conflict",
            {},
            io.BytesIO(body),
        )
        with (
            patch(
                "backend.api.lambda_client.settings",
                SimpleNamespace(orchestrator_local_url="http://127.0.0.1:8001"),
            ),
            patch("backend.api.lambda_client.urlopen", side_effect=error),
        ):
            with self.assertRaises(LambdaInvocationError) as raised:
                OrchestratorLambdaClient(local_mode=True).invoke({"action": "resume"})

        self.assertEqual(raised.exception.remote_error_type, "WorkflowStateError")
        self.assertEqual(raised.exception.remote_message, "Quote is already completed.")

    def test_orchestrator_routes_local_worker_request_to_named_invoke_endpoint(self) -> None:
        with patch(
            "backend.functions.researcher_orchestrator.lambda_invoker.urlopen",
            return_value=FakeHttpResponse(b'{"status":"ok"}'),
        ) as urlopen:
            result = LambdaInvoker(local_mode=True).invoke(
                "researcher_a", {"requirements": "workstation"}
            )

        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:8002/invoke")
        self.assertEqual(json.loads(request.data), {"requirements": "workstation"})
        self.assertEqual(result, {"status": "ok"})

    def test_sqlite_state_survives_store_recreation(self) -> None:
        database_path = Path("backend/tests/local-state-test.sqlite3")
        try:
            store = SQLiteQuoteStateStore(database_path)
            state = {"quote_id": "quote-local", "status": "awaiting_approval"}
            store.save(state)
            self.assertEqual(SQLiteQuoteStateStore(database_path).get("quote-local"), state)
        finally:
            for suffix in ("", "-journal", "-wal", "-shm"):
                Path(f"{database_path}{suffix}").unlink(missing_ok=True)

    def test_local_report_is_saved_to_filesystem_without_s3(self) -> None:
        class FakePisa:
            @staticmethod
            def CreatePDF(_source: str, dest: io.BytesIO) -> SimpleNamespace:
                dest.write(b"%PDF-local")
                return SimpleNamespace(err=0)

        report_directory = Path("backend/tests/local-report-test")
        try:
            with (
                patch(
                    "backend.functions.report_builder.file_tool.settings",
                    SimpleNamespace(
                        local_mode=True,
                        local_report_directory=str(report_directory),
                        report_bucket=None,
                    ),
                ),
                patch.dict(sys.modules, {"xhtml2pdf": SimpleNamespace(pisa=FakePisa)}),
                patch("backend.functions.report_builder.file_tool.boto3.client") as s3,
            ):
                location = build_report_file(
                    {"report_text": "Approved quote"}, "quote-local"
                )

            self.assertTrue(location.startswith("file://"))
            self.assertEqual(
                (report_directory / "quotes" / "quote-local.pdf").read_bytes(),
                b"%PDF-local",
            )
            s3.assert_not_called()
        finally:
            report_path = report_directory / "quotes" / "quote-local.pdf"
            report_path.unlink(missing_ok=True)
            try:
                report_path.parent.rmdir()
                report_directory.rmdir()
            except OSError:
                pass


if __name__ == "__main__":
    unittest.main()
