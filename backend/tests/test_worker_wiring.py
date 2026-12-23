import sys
import unittest
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

from backend.functions.quoter_analyzer.handler import handler as analyzer_handler
from backend.functions.quoter_analyzer.routes import analyze
from backend.functions.quoter_analyzer.schemas import AnalysisRequest
from backend.functions.quoter_analyzer.service import process as analyze_service
from backend.functions.quoter_host.handler import handler as host_handler
from backend.functions.quoter_host.routes import host_workflow
from backend.functions.quoter_host.schemas import HostRequest
from backend.functions.report_builder.file_tool import build_report_file
from backend.functions.report_builder.routes import build_report
from backend.functions.report_builder.schemas import ReportRequest
from backend.functions.report_builder.service import process as build_report_service
from backend.functions.researcher_a.routes import invoke_researcher as invoke_researcher_a
from backend.functions.researcher_a.schemas import ResearchRequest as ResearchARequest
from backend.functions.researcher_b.routes import invoke_researcher as invoke_researcher_b
from backend.functions.researcher_b.schemas import ResearchRequest as ResearchBRequest


class FakeS3Client:
    def __init__(self) -> None:
        self.arguments = None

    def put_object(self, **kwargs: object) -> None:
        self.arguments = kwargs


class WorkerWiringTests(unittest.TestCase):
    def test_http_worker_routes_dispatch_through_lambda_handlers(self) -> None:
        with (
            patch("backend.functions.researcher_a.routes.invoke_worker") as researcher_a,
            patch("backend.functions.researcher_b.routes.invoke_worker") as researcher_b,
            patch("backend.functions.quoter_analyzer.routes.invoke_analyzer") as analyzer,
            patch("backend.functions.quoter_host.routes.invoke_host") as host,
            patch(
                "backend.functions.report_builder.routes.invoke_report_builder"
            ) as report_builder,
        ):
            invoke_researcher_a(
                ResearchARequest(quote_id="q-1", requirements="workstation")
            )
            invoke_researcher_b(
                ResearchBRequest(quote_id="q-1", requirements="workstation")
            )
            analyze(
                AnalysisRequest(
                    action="validate_research",
                    quote_id="q-1",
                    requirements="workstation",
                    researcher_proposals=[{"research": "offer"}],
                )
            )
            host_workflow(
                HostRequest(
                    action="process_feedback",
                    quote_id="q-1",
                    approved=True,
                    proposal={"recommendation": "offer"},
                )
            )
            build_report(
                ReportRequest(quote_id="q-1", proposal={"recommendation": "offer"})
            )

        researcher_a.assert_called_once_with(
            {"quote_id": "q-1", "requirements": "workstation"}, None
        )
        researcher_b.assert_called_once_with(
            {"quote_id": "q-1", "requirements": "workstation"}, None
        )
        analyzer.assert_called_once_with(
            {
                "action": "validate_research",
                "quote_id": "q-1",
                "requirements": "workstation",
                "researcher_proposals": [{"research": "offer"}],
            },
            None,
        )
        host.assert_called_once_with(
            {
                "action": "process_feedback",
                "quote_id": "q-1",
                "proposal": {"recommendation": "offer"},
                "approved": True,
            },
            None,
        )
        report_builder.assert_called_once_with(
            {"quote_id": "q-1", "proposal": {"recommendation": "offer"}}, None
        )

    def test_analyzer_handler_invokes_host_for_quote_approval(self) -> None:
        event = {
            "quote_id": "q-1",
            "requirements": "workstation",
            "researcher_proposals": [{"offers": ["offer"]}],
        }
        with (
            patch(
                "backend.functions.quoter_analyzer.handler.process",
                return_value={"proposal": {"recommendation": "offer"}},
            ),
            patch(
                "backend.functions.quoter_analyzer.handler.HostLambdaInvoker"
            ) as host_invoker,
        ):
            host_invoker.return_value.invoke.return_value = {
                "status": "awaiting_approval",
                "message": "Please review.",
            }
            result = analyzer_handler(event, None)

        self.assertEqual(result["status"], "awaiting_approval")
        self.assertEqual(result["proposal"], {"recommendation": "offer"})
        host_invoker.return_value.invoke.assert_called_once_with(
            {
                "action": "request_approval",
                "quote_id": "q-1",
                "proposal": {"recommendation": "offer"},
            }
        )

    def test_analyzer_http_feedback_contract_reaches_its_handler(self) -> None:
        request = AnalysisRequest(
            action="process_feedback",
            quote_id="q-1",
            feedback="include a warranty",
            proposal={"recommendation": "offer"},
        )
        with patch(
            "backend.functions.quoter_analyzer.routes.invoke_analyzer"
        ) as analyzer:
            analyze(request)

        analyzer.assert_called_once_with(
            {
                "action": "process_feedback",
                "quote_id": "q-1",
                "feedback": "include a warranty",
                "proposal": {"recommendation": "offer"},
            },
            None,
        )

    def test_analyzer_service_accepts_feedback_without_research_fields(self) -> None:
        with patch(
            "backend.functions.quoter_analyzer.service.HuggingFaceService.generate",
            return_value="Add a warranty requirement.",
        ):
            result = analyze_service(
                {
                    "action": "process_feedback",
                    "quote_id": "q-1",
                    "feedback": "include a warranty",
                    "proposal": {"recommendation": "offer"},
                }
            )

        self.assertEqual(
            result,
            {
                "quote_id": "q-1",
                "feedback_analysis": "Add a warranty requirement.",
            },
        )

    def test_approved_host_handler_invokes_report_builder(self) -> None:
        event = {
            "action": "process_feedback",
            "quote_id": "q-1",
            "approved": True,
            "proposal": {"recommendation": "offer"},
        }
        with (
            patch(
                "backend.functions.quoter_host.handler.process",
                return_value={"human_satisfied": True},
            ),
            patch(
                "backend.functions.quoter_host.handler.ReportBuilderLambdaInvoker"
            ) as report_invoker,
        ):
            report_invoker.return_value.invoke.return_value = {
                "report_location": "s3://reports/quotes/q-1.pdf"
            }
            result = host_handler(event, None)

        self.assertEqual(
            result,
            {
                "human_satisfied": True,
                "report": {"report_location": "s3://reports/quotes/q-1.pdf"},
            },
        )
        report_invoker.return_value.invoke.assert_called_once_with(
            {"quote_id": "q-1", "proposal": {"recommendation": "offer"}}
        )

    def test_report_builder_uploads_a_pdf_to_the_configured_bucket(self) -> None:
        s3 = FakeS3Client()
        pisa_module = ModuleType("xhtml2pdf")
        pisa_module.pisa = SimpleNamespace(
            CreatePDF=lambda source, dest: (
                dest.write(b"%PDF-test"),
                SimpleNamespace(err=0),
            )[1]
        )
        with (
            patch(
                "backend.functions.report_builder.file_tool.settings",
                SimpleNamespace(report_bucket="reports-test"),
            ),
            patch(
                "backend.functions.report_builder.file_tool.boto3.client",
                return_value=s3,
            ),
            patch.dict(sys.modules, {"xhtml2pdf": pisa_module}),
        ):
            location = build_report_file(
                {"report_text": "Recommended <workstation>"},
                "quote-123",
            )

        self.assertEqual(location, "s3://reports-test/quotes/quote-123.pdf")
        self.assertEqual(s3.arguments["Bucket"], "reports-test")
        self.assertEqual(s3.arguments["Key"], "quotes/quote-123.pdf")
        self.assertEqual(s3.arguments["Body"], b"%PDF-test")
        self.assertEqual(s3.arguments["ContentType"], "application/pdf")

    def test_report_service_passes_generated_text_to_the_file_tool(self) -> None:
        with (
            patch(
                "backend.functions.report_builder.service.HuggingFaceService.generate",
                return_value="Approved quote report",
            ),
            patch(
                "backend.functions.report_builder.service.build_report_file",
                return_value="s3://reports/quotes/q-1.pdf",
            ) as file_tool,
        ):
            result = build_report_service(
                {"quote_id": "q-1", "proposal": {"recommendation": "offer"}}
            )

        self.assertEqual(result, {"report_location": "s3://reports/quotes/q-1.pdf"})
        file_tool.assert_called_once_with(
            {
                "proposal": {"recommendation": "offer"},
                "report_text": "Approved quote report",
            },
            "q-1",
        )

    def test_report_builder_fails_explicitly_without_a_bucket(self) -> None:
        with (
            patch(
                "backend.functions.report_builder.file_tool.settings",
                SimpleNamespace(report_bucket=None),
            ),
            patch("backend.functions.report_builder.file_tool.boto3.client") as client,
            self.assertRaisesRegex(RuntimeError, "REPORT_BUCKET"),
        ):
            build_report_file({"report_text": "quote"}, "q-1")

        client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
