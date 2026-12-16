"""Evaluate product-level Recall@K against a running search API."""

import argparse
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.evaluation.recall import EvaluationDataset, evaluate


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument("--cases", type=Path, default=Path("evaluation/recall_cases.json"))
    parser.add_argument("--k", type=int, nargs="+", default=[3, 5, 10])
    args = parser.parse_args()

    try:
        dataset = EvaluationDataset.model_validate_json(args.cases.read_text(encoding="utf-8"))
        with requests.Session() as session:
            report = evaluate(dataset, args.api_url, args.k, session)
    except (OSError, ValueError, RuntimeError, requests.RequestException) as exc:
        parser.exit(1, f"Recall evaluation failed: {exc}\n")
    # print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
