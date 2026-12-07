import unittest
from unittest.mock import Mock

import requests

from app.evaluation.recall import EvaluationCase, EvaluationDataset, catalog_digest, evaluate, recall_at_k


def boot(boot_id):
    return {
        "id": boot_id,
        "name": boot_id,
        "brand": "Example",
        "category": "work",
        "color": "black",
        "material": "leather",
        "price": 100,
        "waterproof": False,
        "description": "Work boot",
    }


class RecallTest(unittest.TestCase):
    def test_recall_uses_unique_ids_within_the_original_cutoff(self):
        ranked = ["A", "A", "B", "C"]
        self.assertAlmostEqual(recall_at_k(ranked, ["A", "B", "C"], 2), 1 / 3)
        self.assertAlmostEqual(recall_at_k(ranked, ["A", "B", "C"], 3), 2 / 3)
        self.assertEqual(recall_at_k(ranked, ["A", "B", "C"], 10), 1.0)

    def test_empty_labels_are_not_applicable_and_invalid_k_fails(self):
        self.assertIsNone(recall_at_k(["A"], [], 3))
        with self.assertRaises(ValueError):
            recall_at_k(["A"], ["A"], 0)

    def test_evaluate_searches_once_per_case_and_excludes_unanswerable_cases(self):
        catalog = [boot("A"), boot("B"), boot("C")]
        dataset = EvaluationDataset(
            catalog_sha256=catalog_digest(catalog),
            cases=[
                EvaluationCase(id="positive", query="work boots", mode="keyword", relevant_ids=["A", "C"]),
                EvaluationCase(id="no-match", query="rain boots", mode="keyword", relevant_ids=[]),
            ],
        )
        session = Mock()
        session.get.return_value.json.return_value = catalog
        session.post.side_effect = [
            Mock(json=Mock(return_value={"results": [{"boot": {"id": "B"}}, {"boot": {"id": "A"}}]})),
            Mock(json=Mock(return_value={"results": []})),
        ]

        report = evaluate(dataset, "http://example.test", [1, 2], session)

        self.assertEqual(session.post.call_count, 2)
        self.assertEqual(session.post.call_args_list[0].kwargs["json"]["top_k"], 2)
        self.assertEqual(report["cases"][0]["recall_at_k"], {"1": 0.0, "2": 0.5})
        self.assertIsNone(report["cases"][1]["recall_at_k"]["1"])
        self.assertEqual(report["summary"]["2"], {"mean_recall": 0.5, "eligible_cases": 1})
        self.assertEqual(report["not_applicable_cases"], 1)

    def test_catalog_mismatch_and_unknown_labels_fail(self):
        catalog = [boot("A")]
        session = Mock()
        session.get.return_value.json.return_value = catalog
        mismatch = EvaluationDataset(
            catalog_sha256="0" * 64,
            cases=[EvaluationCase(id="case", query="work", relevant_ids=["A"])],
        )
        with self.assertRaisesRegex(ValueError, "snapshot"):
            evaluate(mismatch, "http://example.test", [3], session)
        unknown = EvaluationDataset(
            catalog_sha256=catalog_digest(catalog),
            cases=[EvaluationCase(id="case", query="work", relevant_ids=["missing"])],
        )
        with self.assertRaisesRegex(ValueError, "missing"):
            evaluate(unknown, "http://example.test", [3], session)
        session.post.assert_not_called()

    def test_search_failure_is_reported_instead_of_scored(self):
        catalog = [boot("A")]
        dataset = EvaluationDataset(
            catalog_sha256=catalog_digest(catalog),
            cases=[EvaluationCase(id="failed", query="work", relevant_ids=["A"])],
        )
        session = Mock()
        session.get.return_value.json.return_value = catalog
        session.post.side_effect = requests.Timeout("timed out")
        with self.assertRaisesRegex(RuntimeError, "failed.*timed out"):
            evaluate(dataset, "http://example.test", [3], session)

    def test_unknown_search_result_is_reported(self):
        catalog = [boot("A")]
        dataset = EvaluationDataset(
            catalog_sha256=catalog_digest(catalog),
            cases=[EvaluationCase(id="case", query="work", relevant_ids=["A"])],
        )
        session = Mock()
        session.get.return_value.json.return_value = catalog
        session.post.return_value.json.return_value = {"results": [{"boot": {"id": "missing"}}]}
        with self.assertRaisesRegex(ValueError, "returned unknown boot IDs"):
            evaluate(dataset, "http://example.test", [3], session)

    def test_all_no_match_cases_have_no_macro_score(self):
        catalog = [boot("A")]
        dataset = EvaluationDataset(
            catalog_sha256=catalog_digest(catalog),
            cases=[EvaluationCase(id="no-match", query="rain", relevant_ids=[])],
        )
        session = Mock()
        session.get.return_value.json.return_value = catalog
        session.post.return_value.json.return_value = {"results": []}
        report = evaluate(dataset, "http://example.test", [3], session)
        self.assertEqual(report["summary"]["3"], {"mean_recall": None, "eligible_cases": 0})


if __name__ == "__main__":
    unittest.main()
