from __future__ import annotations

import hashlib
import json
from typing import Annotated, Sequence

import requests
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from app.core.models import Boot, Filters, SearchMode


NonEmptyString = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class EvaluationFilters(Filters):
    model_config = ConfigDict(extra="forbid")


class EvaluationCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: NonEmptyString
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512)]
    mode: SearchMode = "keyword"
    filters: EvaluationFilters = Field(default_factory=EvaluationFilters)
    relevant_ids: list[NonEmptyString]

    @field_validator("relevant_ids")
    @classmethod
    def unique_relevant_ids(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)):
            raise ValueError("relevant_ids must not contain duplicates")
        return values

    @model_validator(mode="after")
    def text_mode_only(self) -> EvaluationCase:
        if self.mode == "image":
            raise ValueError("image mode is not supported by this text-only evaluator")
        return self


class EvaluationDataset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    catalog_sha256: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    cases: list[EvaluationCase] = Field(min_length=1)

    @field_validator("cases")
    @classmethod
    def unique_case_ids(cls, cases: list[EvaluationCase]) -> list[EvaluationCase]:
        if len({case.id for case in cases}) != len(cases):
            raise ValueError("case IDs must be unique")
        return cases


class _ResultBoot(BaseModel):
    id: NonEmptyString


class _Result(BaseModel):
    boot: _ResultBoot


class _SearchResults(BaseModel):
    results: list[_Result]


def _catalog_boots(catalog: list[dict]) -> list[Boot]:
    boots = [Boot.model_validate(item) for item in catalog]
    if len({boot.id for boot in boots}) != len(boots):
        raise ValueError("catalog contains duplicate boot IDs")
    return sorted(boots, key=lambda boot: boot.id)


def catalog_digest(catalog: list[dict]) -> str:
    normalized = [boot.model_dump(mode="json") for boot in _catalog_boots(catalog)]
    encoded = json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def recall_at_k(ranked_ids: Sequence[str], relevant_ids: Sequence[str], k: int) -> float | None:
    if k <= 0:
        raise ValueError("k must be positive")
    relevant = set(relevant_ids)
    if not relevant:
        return None
    return len(set(ranked_ids[:k]) & relevant) / len(relevant)


def evaluate(
    dataset: EvaluationDataset, api_url: str, cutoffs: Sequence[int], session: requests.Session
) -> dict:
    if not cutoffs or any(k < 1 or k > 24 for k in cutoffs):
        raise ValueError("each cutoff must be between 1 and 24")
    if len(set(cutoffs)) != len(cutoffs):
        raise ValueError("cutoffs must be unique")

    base_url = api_url.rstrip("/")
    response = session.get(f"{base_url}/boots", params={"limit": 10000}, timeout=30)
    response.raise_for_status()
    catalog = response.json()
    if not isinstance(catalog, list) or len(catalog) >= 10000:
        raise ValueError("catalog response is invalid or may be truncated at 10000 items")
    actual_digest = catalog_digest(catalog)
    if actual_digest != dataset.catalog_sha256:
        raise ValueError(
            f"catalog snapshot mismatch: expected {dataset.catalog_sha256}, got {actual_digest}"
        )
    catalog_ids = {boot.id for boot in _catalog_boots(catalog)}
    for case in dataset.cases:
        unknown = set(case.relevant_ids) - catalog_ids
        if unknown:
            raise ValueError(f"case {case.id} has unknown relevant IDs: {', '.join(sorted(unknown))}")

    case_reports = []
    for case in dataset.cases:
        request = {
            "query": case.query,
            "mode": case.mode,
            "filters": case.filters.model_dump(exclude_none=True),
            "top_k": max(cutoffs),
            "use_cache": False,
        }
        try:
            response = session.post(f"{base_url}/search", json=request, timeout=120)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError(f"search request failed for case {case.id}: {exc}") from exc
        try:
            results = _SearchResults.model_validate(response.json()).results
        except ValueError as exc:
            raise ValueError(f"invalid search response for case {case.id}: {exc}") from exc
        ranked_ids = [result.boot.id for result in results]
        unknown_results = set(ranked_ids) - catalog_ids
        if unknown_results:
            raise ValueError(
                f"case {case.id} returned unknown boot IDs: {', '.join(sorted(unknown_results))}"
            )
        case_reports.append({
            "id": case.id,
            "mode": case.mode,
            "relevant_ids": case.relevant_ids,
            "ranked_ids": ranked_ids,
            "recall_at_k": {str(k): recall_at_k(ranked_ids, case.relevant_ids, k) for k in cutoffs},
        })

    summary = {}
    for k in cutoffs:
        values = [report["recall_at_k"][str(k)] for report in case_reports]
        eligible = [value for value in values if value is not None]
        summary[str(k)] = {
            "mean_recall": sum(eligible) / len(eligible) if eligible else None,
            "eligible_cases": len(eligible),
        }
    return {
        "catalog_sha256": actual_digest,
        "total_cases": len(case_reports),
        "not_applicable_cases": sum(not case.relevant_ids for case in dataset.cases),
        "summary": summary,
        "cases": case_reports,
    }
