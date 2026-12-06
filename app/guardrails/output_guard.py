"""
Output guardrails — hallucination detection for the generated answer.

"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.core.models import Boot, SearchResult

SKU = re.compile(r"\bBOOT-\d{3}\b")
PRICE = re.compile(r"\$\s?(\d+(?:\.\d{1,2})?)")

# Grounding check for LLM-generated answers against retrieved products.
# dataclass for reporting grounding issues.
# Usage:
#   report = check_grounding(answer, results, catalog)
#   if not report.grounded:
#       handle_issues(report.issues)
@dataclass
class GroundingReport:
    grounded: bool
    issues: list[str] = field(default_factory=list)


def check_grounding(answer: str, results: list[SearchResult], catalog: dict[str, Boot]) -> GroundingReport:
    issues: list[str] = []
    shown = {r.boot.id for r in results}

    # Check SKUs mentioned in the answer against retrieved products.
    # Find all SKUs in the answer and ensure they are among the retrieved products.
    for sku in set(SKU.findall(answer)):
        if sku not in shown:
            issues.append(f"mentions SKU {sku} that was not retrieved")

    # Remove the names of shown products first (longest first), so a shown "Cascade II"
    # doesn't make the unshown "Cascade" look mentioned (substring false positive).
    remaining = answer.lower()

    # Check product names mentioned in the answer against retrieved products.
    # Remove the names of retrieved products from the answer to avoid false positives for unshown products.
    for name in sorted({r.boot.name.lower() for r in results}, key=len, reverse=True):
        remaining = remaining.replace(name, " ")

    # At this point, 'remaining' contains the answer text with all retrieved product names removed.
    # Now check if any unshown products are mentioned in the remaining text.
    for boot in catalog.values():
        if boot.id not in shown and re.search(rf"\b{re.escape(boot.name.lower())}\b", remaining):
            issues.append(f"mentions product '{boot.name}' that was not retrieved")

    allowed_prices = {round(r.boot.price, 2) for r in results}
    for p in PRICE.findall(answer):
        value = round(float(p), 2)
        # tolerate prices the user asked about ("under $200") — only flag cents-precise prices
        if "." in p and value not in allowed_prices:
            issues.append(f"mentions price ${p} that matches no retrieved product")

    return GroundingReport(grounded=not issues, issues=issues)
