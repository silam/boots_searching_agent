import sys
from pathlib import Path
import time

from numpy.ma import ids
import json

from sqlalchemy import engine


# Evaluation script for retrieval systems
# This script evaluates different retrieval systems against a golden set of queries and relevant documents.
# The evaluation metrics include Precision at 5, Recall at 10, Mean Reciprocal Rank, and Normalized Discounted Cumulative Gain at 10.
if __package__ in (None, ""):
    # Add the project root to the system path for module resolution
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.agent.graph import BootSearchAgent
from app.agent.graph import BootSearchAgent
from app.core.config import get_settings
from app.core.container import get_engine

def relevant_ids(rule: dict, catalog) -> set[str]:
    # Return the set of document IDs from the catalog that match the given rule
    # Each document in the catalog is checked against the rule.
    # A document matches if all key-value pairs in the rule are equal to the corresponding attributes of the document.  
    return {b.id for b in catalog.values() if all(getattr(b, k) == v for k, v in rule.items())}


def evaluate(systems: list[str] | None = None,
            golden_path : Path | None = None) -> dict:
    s = get_settings()
    engine = get_engine()
    golden = json.loads(
        (golden_path or s.data_dir / "eval" / "golden_set.json").read_text())["queries"]


    from app.agent.graph import BootSearchAgent
    from app.agent.llm import LLMClient
    agent = BootSearchAgent(engine, LLMClient(s), s)
    llm_client = LLMClient(s)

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
            # Get the relevant document IDs for the current query
            # Retrieve the relevant document IDs for the current query
            rel = relevant_ids(q["relevant"], engine.catalog)
            # return: {'BOOT-047', 'BOOT-046', 'BOOT-043', 'BOOT-041', 'BOOT-045', 'BOOT-048', 'BOOT-044', 'BOOT-042'}

            t0 = time.perf_counter()
    



        return rel

if __name__ == "__main__":
    rep = evaluate()
    print(rep)
        
    
