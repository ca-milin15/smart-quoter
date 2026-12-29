import html
import io
from pathlib import Path
from typing import Any
from urllib.parse import quote

import boto3

from backend.functions.report_builder.config import settings


def build_report_file(proposal: Any, quote_id: str) -> str:
    if not isinstance(quote_id, str) or not quote_id.strip():
        raise ValueError("quote_id is required to build the report.")
    if not isinstance(proposal, dict):
        raise ValueError("Report content must be an object.")
    report_text = proposal.get("report_text")
    if not isinstance(report_text, str) or not report_text.strip():
        raise ValueError("report_text is required to build the report.")
    local_mode = getattr(settings, "local_mode", False)
    if not local_mode and not settings.report_bucket:
        raise RuntimeError("REPORT_BUCKET must be configured.")

    from xhtml2pdf import pisa

    body = html.escape(report_text).replace("\n", "<br />\n")
    source = (
        "<html><head><meta charset='utf-8' />"
        "<style>body { font-family: Helvetica; font-size: 11pt; }</style>"
        "</head><body>"
        f"<h1>Equipment quote: {html.escape(quote_id)}</h1><p>{body}</p>"
        "</body></html>"
    )
    pdf = io.BytesIO()
    result = pisa.CreatePDF(source, dest=pdf)
    if result.err:
        raise RuntimeError("Could not render the quote report as a PDF.")

    object_key = f"quotes/{quote(quote_id, safe='')}.pdf"
    if local_mode:
        report_path = Path(settings.local_report_directory) / object_key
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_bytes(pdf.getvalue())
        return report_path.resolve().as_uri()

    boto3.client("s3").put_object(
        Bucket=settings.report_bucket,
        Key=object_key,
        Body=pdf.getvalue(),
        ContentType="application/pdf",
    )
    return f"s3://{settings.report_bucket}/{object_key}"
