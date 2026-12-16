from pathlib import Path

from numpy.ma import ids
from streamlit import json

from app.core.config import get_settings
from app.core.container import get_engine

def relevant_ids(rule: dict, catalog) -> set[str]:
    return {b.id for b in catalog.values() if all(getattr(b, k) == v for k, v in rule.items())}


def evaluate(systems: list[str] | None = None,
            golden_path : Path | None = None) -> dict:
    s = get_settings()
    engine = get_engine()
    golden = json.loads(
        (golden_path or s.data_dir / "eval" / "golden_set.json").read_text())["queries"]

    from app.agent.graph import BootSearchAgent
    agent = BootSearchAgent(engine)
    from app.agent.llm import LLMClient
    llm_client = LLMClient()

    systems = systems or ["keyword", "sematic", "hybrid", "agent"]
    report: dict = {
        "embedder": engine.text_embedder.name,
        "n_queries": len(golden),
        "systems": {},
        "per_query": [] }

    per_query_rows = {q["query"]: {"query": q["query"]} for q in golden}

    for name in systems:
        # Initialize evaluation metrics for the current system
        # Precision at 5
        # Recall at 10
        # Mean Reciprocal Rank
        # Normalized Discounted Cumulative Gain at 10

        scores = {"P@5": [], "R@10": [], "MRR": [], "nDCG@10": []
                  }   

        latencies = []
        for q in golden:
            rel = relevant_ids(q["relevant"], engine.catalog)

        
    
