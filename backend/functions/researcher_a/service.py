from typing import Any

from backend.functions.researcher_a.schemas import ResearchRequest
from backend.functions.researcher_a.web_research import search_vendor_offers


def process(event: dict[str, Any]) -> dict[str, Any]:
    request = ResearchRequest(**event)
    offers = search_vendor_offers(request.requirements)
    return {"quote_id": request.quote_id, "provider": "deepseek", "offers": offers}
