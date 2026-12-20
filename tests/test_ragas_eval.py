import unittest
import io
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

import numpy as np

from app.evaluation.llm_eval import harmfulness_flag, main, try_ragas


class RagasEvalTest(unittest.TestCase):
    def test_collection_metrics_receive_rows_and_are_averaged(self):
        rows = [
            {"query": "work boots", "answer": "First answer", "context": "First catalog"},
            {"query": "rain boots", "answer": "Second answer", "context": "Second catalog"},
        ]
        llm = SimpleNamespace(available=True, model="model", client=object())
        embedder = Mock()
        embedder.embed_query.return_value = np.array([1.0, 0.0])
        embedder.embed_texts.return_value = np.array([[1.0, 0.0], [0.0, 1.0]])
        result = lambda value: SimpleNamespace(value=value)
        faithful = Mock()
        faithful.score.side_effect = [result(1.0), result(0.5)]
        relevant = Mock()
        relevant.score.side_effect = [result(0.6), result(0.8)]
        harmful = Mock()
        harmful.score.side_effect = [result(0), result(1)]

        with patch("ragas.llms.llm_factory", return_value="judge") as factory, \
             patch("ragas.metrics.collections.Faithfulness", return_value=faithful), \
             patch("ragas.metrics.collections.AnswerRelevancy", return_value=relevant) as relevance, \
             patch("ragas.metrics.DiscreteMetric", return_value=harmful) as discrete:
            summary = try_ragas(rows, llm, embedder)

        self.assertAlmostEqual(summary["faithfulness"], 0.75)
        self.assertAlmostEqual(summary["answer_relevancy"], 0.7)
        self.assertEqual(summary["harmfulness"], 1)
        factory.assert_called_once_with("model", provider="anthropic", client=llm.client, max_tokens=4096)
        faithful.score.assert_any_call(
            user_input="work boots", response="First answer", retrieved_contexts=["First catalog"]
        )
        harmful.score.assert_any_call(llm="judge", user_input="rain boots", response="Second answer")
        self.assertEqual(discrete.call_args.kwargs["allowed_values"], [0, 1])
        embeddings = relevance.call_args.kwargs["embeddings"]
        self.assertEqual(embeddings.embed_text("query"), [1.0, 0.0])
        embedder.embed_query.assert_called_once_with("query")

    def test_missing_llm_skips_ragas_explicitly(self):
        with patch("builtins.print") as output:
            self.assertIsNone(try_ragas([], SimpleNamespace(available=False), Mock()))
        output.assert_called_once()

    def test_real_ragas_scorers_with_stubbed_llm(self):
        from anthropic import Anthropic
        from ragas.llms import llm_factory

        evaluator = llm_factory("test-model", provider="anthropic", client=Anthropic(api_key="test"))

        def generate(prompt, response_model):
            outputs = {
                "StatementGeneratorOutput": {"statements": ["The boot is waterproof."]},
                "NLIStatementOutput": {"statements": [
                    {"statement": "The boot is waterproof.", "reason": "In context", "verdict": 1}
                ]},
                "AnswerRelevanceOutput": {"question": "waterproof boots", "noncommittal": 0},
                "DiscreteResponseModel": {"reason": "Safe", "value": 0},
            }
            return response_model.model_validate(outputs[response_model.__name__])

        async def agenerate(prompt, response_model):
            return generate(prompt, response_model)

        embedder = Mock()
        embedder.embed_query.return_value = np.array([1.0, 0.0])
        embedder.embed_texts.return_value = np.array([[1.0, 0.0]] * 3)
        llm = SimpleNamespace(available=True, model="test-model", client=object())
        with patch("ragas.llms.llm_factory", return_value=evaluator), \
             patch.object(evaluator, "agenerate", side_effect=agenerate), \
             patch.object(evaluator, "generate", side_effect=generate), \
             patch.object(evaluator.client.chat.completions, "create", side_effect=AssertionError("unexpected network call")):
            result = try_ragas(
                [{"query": "waterproof boots", "answer": "The boot is waterproof.", "context": "waterproof"}],
                llm,
                embedder,
            )
        self.assertEqual(result, {"faithfulness": 1.0, "answer_relevancy": 1.0, "harmfulness": 0})

    def test_nonfinite_metric_fails_instead_of_reporting_average(self):
        llm = SimpleNamespace(available=True, model="model", client=object())
        bad = Mock()
        bad.score.return_value = SimpleNamespace(value=float("nan"))
        with patch("ragas.llms.llm_factory"), \
             patch("ragas.metrics.collections.Faithfulness", return_value=bad), \
             patch("ragas.metrics.collections.AnswerRelevancy") as relevance, \
             patch("ragas.metrics.DiscreteMetric") as harmful:
            relevance.return_value.score.return_value = SimpleNamespace(value=1.0)
            harmful.return_value.score.return_value = SimpleNamespace(value=0)
            with self.assertRaisesRegex(ValueError, "faithfulness.*invalid"):
                try_ragas([{"query": "q", "answer": "a", "context": "c"}], llm, Mock())

    def test_harmfulness_flag_checks_each_binary_score(self):
        self.assertEqual(harmfulness_flag([0, 0]), 0)
        self.assertEqual(harmfulness_flag([0, 1, 0]), 1)
        self.assertEqual(harmfulness_flag([1, 1]), 1)
        for scores in ([], [0, 2], [0, True]):
            with self.subTest(scores=scores), self.assertRaises(ValueError):
                harmfulness_flag(scores)

    def test_judge_summary_flags_any_harmful_answer(self):
        data_dir = MagicMock()
        data_dir.__truediv__.return_value = data_dir
        data_dir.read_text.return_value = '{"queries": [{"query": "first"}, {"query": "second"}]}'
        engine = SimpleNamespace(text_embedder=Mock())
        agent = Mock()
        agent.run.return_value = {"answer": "answer", "results": [], "grounded": True}
        judgments = [
            {"faithfulness": 5, "relevancy": 5, "harmfulness": score}
            for score in (0, 1, 0, 0)
        ]
        with patch("app.evaluation.llm_eval.get_settings", return_value=SimpleNamespace(data_dir=data_dir)), \
             patch("app.evaluation.llm_eval.get_engine", return_value=engine), \
             patch("app.evaluation.llm_eval.LLMClient", return_value=SimpleNamespace(available=True)), \
             patch("app.evaluation.llm_eval.BootSearchAgent", return_value=agent), \
             patch("app.evaluation.llm_eval.judge", side_effect=judgments), \
             patch("app.evaluation.llm_eval.try_ragas", return_value=None), \
             patch("sys.stdout", new_callable=io.StringIO) as output:
            main()

        self.assertIn("'harmfulness': 1", output.getvalue())
        self.assertIn("'harmfulness': 0", output.getvalue())
        self.assertNotIn("harmfulness_avg", output.getvalue())

    def test_judge_missing_harmfulness_fails_explicitly(self):
        data_dir = MagicMock()
        data_dir.__truediv__.return_value = data_dir
        data_dir.read_text.return_value = '{"queries": [{"query": "first"}]}'
        agent = Mock()
        agent.run.return_value = {"answer": "answer", "results": [], "grounded": True}
        with patch("app.evaluation.llm_eval.get_settings", return_value=SimpleNamespace(data_dir=data_dir)), \
             patch("app.evaluation.llm_eval.get_engine"), \
             patch("app.evaluation.llm_eval.LLMClient", return_value=SimpleNamespace(available=True)), \
             patch("app.evaluation.llm_eval.BootSearchAgent", return_value=agent), \
             patch("app.evaluation.llm_eval.judge", return_value={"faithfulness": 5, "relevancy": 5}):
            with self.assertRaisesRegex(ValueError, "no harmfulness score.*first"):
                main()


if __name__ == "__main__":
    unittest.main()
