import unittest
from unittest.mock import Mock

from app.agent.graph import BootSearchAgent
from app.agent.llm import LLMClient
from app.core.config import Settings
from app.retrieval.search_engine import SearchEngine


class AgentStateTest(unittest.TestCase):
    def test_understanding_reaches_retrieval_and_output(self):
        settings = Settings(anthropic_api_key=None)
        engine = Mock(spec=SearchEngine)
        engine.available_tools.return_value = ["keyword", "semantic", "image"]
        engine.retrieve.return_value = ({}, {})
        engine.fuse.return_value = []
        engine.catalog = {}
        agent = BootSearchAgent(engine, LLMClient(settings), settings)

        result = agent.run(query="waterproof hiking boots", mode="hybrid")

        plan = engine.retrieve.call_args.args[0]
        self.assertEqual(plan.query, "waterproof hiking boots")
        self.assertEqual(plan.filters.category, "hiking")
        self.assertTrue(plan.filters.waterproof)
        self.assertEqual(result["search_text"], plan.query)
        self.assertEqual(result["intent"], "describe")
        self.assertEqual(result["understood_by"], "rules")
        self.assertEqual(result["relaxed"], [])
        self.assertTrue(result["grounded"])
        self.assertEqual(result["grounding_issues"], [])

    def test_clarifying_question_survives_graph(self):
        settings = Settings(anthropic_api_key=None)
        engine = Mock(spec=SearchEngine)
        engine.available_tools.return_value = ["keyword", "semantic", "image"]
        engine.retrieve.return_value = ({}, {})
        engine.fuse.return_value = []
        engine.catalog = {}
        agent = BootSearchAgent(engine, LLMClient(settings), settings)

        result = agent.run(query="boots", mode="hybrid")

        self.assertTrue(result["clarifying_question"])


if __name__ == "__main__":
    unittest.main()
