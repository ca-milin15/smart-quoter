import io
import json
import unittest
from unittest.mock import patch

from backend.functions.researcher_orchestrator.lambda_invoker import (
    LambdaInvocationError,
    LambdaInvoker,
)


class FakeLambdaClient:
    def __init__(self, response: dict) -> None:
        self.response = response
        self.arguments = None

    def invoke(self, **kwargs: object) -> dict:
        self.arguments = kwargs
        return self.response


class LambdaInvokerTests(unittest.TestCase):
    def test_invokes_configured_function_and_decodes_object_response(self) -> None:
        client = FakeLambdaClient({"Payload": io.BytesIO(b'{"status":"ok"}')})
        invoker = LambdaInvoker(
            client=client,
            function_names={"researcher_a": "researcher-a-test"},
        )

        result = invoker.invoke("researcher_a", {"requirements": "workstation"})

        self.assertEqual(result, {"status": "ok"})
        self.assertEqual(client.arguments["FunctionName"], "researcher-a-test")
        self.assertEqual(client.arguments["InvocationType"], "RequestResponse")
        self.assertEqual(
            json.loads(client.arguments["Payload"]),
            {"requirements": "workstation"},
        )

    def test_invokes_host_from_default_function_map(self) -> None:
        client = FakeLambdaClient({"Payload": io.BytesIO(b'{"human_satisfied":true}')})
        with patch(
            "backend.functions.researcher_orchestrator.lambda_invoker.FUNCTION_NAMES",
            {"quoter_host": "quoter-host-test"},
        ):
            invoker = LambdaInvoker(client=client)

        result = invoker.invoke("quoter_host", {"approved": True})

        self.assertEqual(result, {"human_satisfied": True})
        self.assertEqual(client.arguments["FunctionName"], "quoter-host-test")

    def test_surfaces_unimplemented_remote_worker(self) -> None:
        client = FakeLambdaClient(
            {
                "FunctionError": "Unhandled",
                "Payload": io.BytesIO(
                    b'{"errorType":"NotImplementedError","errorMessage":"worker TODO"}'
                ),
            }
        )
        invoker = LambdaInvoker(
            client=client,
            function_names={"researcher_a": "researcher-a-test"},
        )

        with self.assertRaises(NotImplementedError) as error:
            invoker.invoke("researcher_a", {})

        self.assertIn("worker TODO", str(error.exception))

    def test_wraps_other_remote_lambda_errors(self) -> None:
        client = FakeLambdaClient(
            {
                "FunctionError": "Unhandled",
                "Payload": io.BytesIO(
                    b'{"errorType":"RuntimeError","errorMessage":"worker failed"}'
                ),
            }
        )
        invoker = LambdaInvoker(
            client=client,
            function_names={"researcher_a": "researcher-a-test"},
        )

        with self.assertRaises(LambdaInvocationError) as error:
            invoker.invoke("researcher_a", {})

        self.assertEqual(error.exception.remote_error_type, "RuntimeError")
        self.assertEqual(error.exception.remote_message, "worker failed")


if __name__ == "__main__":
    unittest.main()
