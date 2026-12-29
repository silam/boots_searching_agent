import sys
from pathlib import Path
import time
import math
import statistics

from PIL import report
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
from app.retrieval.search_engine import RetrievalPlan

def relevant_ids(rule: dict, catalog) -> set[str]:
    # Return the set of document IDs from the catalog that match the given rule
    # Each document in the catalog is checked against the rule.
    # A document matches if all key-value pairs in the rule are equal to the corresponding attributes of the document.  
    return {b.id for b in catalog.values() if all(getattr(b, k) == v for k, v in rule.items())}

# Evaluation metric functions
# Precision at K
# Ref: https://medium.com/@vg7134/recall-k-precision-k-mrr-and-ndcg-explained-like-youre-5-with-code-0a26118b11af

def precision_at(ranked, rel, k):
    # Calculate precision at K for the ranked list against the relevant set
    # ranked: list of retrieved document IDs
    # rel: set of relevant document IDs
    # k: cutoff for precision calculation
    # Returns the precision at K as a float between 0 and 1
    # Definition: 
    # Precision at K is the proportion of retrieved documents in the top K that are relevant.
    # Ref: https://medium.com/@vg7134/recall-k-precision-k-mrr-and-ndcg-explained-like-youre-5-with-code-0a26118b11af

    return sum(1 for x in ranked[:k] if x in rel) / k

# Recall at K

def recall_at(ranked, rel, k):

    # Calculate recall at K for the ranked list against the relevant set
    # ranked: list of retrieved document IDs
    # rel: set of relevant document IDs
    # k: cutoff for recall calculation
    # Returns the recall at K as a float between 0 and 1
    # Definition: 
    # Recall at K is the proportion of relevant documents that are retrieved in the top K.

    return sum(1 for x in ranked[:k] if x in rel) / max(len(rel), 1)

# Mean Reciprocal Rank (MRR)
def mrr(ranked, rel):
    # Calculate Mean Reciprocal Rank for the ranked list against the relevant set
    # ranked: list of retrieved document IDs
    # rel: set of relevant document IDs
    # Returns the MRR as a float between 0 and 1
    # Definition: 
    # MRR is the average of the reciprocal ranks of the first relevant document in the ranked list.
    return next((1 / i for i, x in enumerate(ranked, 1) if x in rel), 0.0)

# Normalized Discounted Cumulative Gain (nDCG) at K
def ndcg_at(ranked, rel, k):
    # Calculate nDCG at K for the ranked list against the relevant set
    # ranked: list of retrieved document IDs
    # rel: set of relevant document IDs
    # k: cutoff for nDCG calculation
    # Returns the nDCG at K as a float between 0 and 1
    # Definition: 
    # nDCG at K is the DCG at K normalized by the ideal DCG at K.
    dcg = sum(1 / math.log2(i + 1) for i, x in enumerate(ranked[:k], 1) if x in rel)
    ideal = sum(1 / math.log2(i + 1) for i in range(1, min(len(rel), k) + 1))
    return dcg / ideal if ideal else 0.0

def to_markdown(report: dict) -> str:
    cols = ["P@5", "R@10", "MRR", "nDCG@10", "p50_ms", "p95_ms"]
    lines = [f"Embedder: `{report['embedder']}` — {report['n_queries']} golden queries\n",
             "| system | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for name, row in report["systems"].items():
        lines.append(f"| {name} | " + " | ".join(str(row[c]) for c in cols) + " |")
    return "\n".join(lines)


def evaluate(systems: list[str] | None = None,
            golden_path : Path | None = None) -> dict:
    

   
    
    s = get_settings()
    engine = get_engine()
    golden = json.loads(
        (golden_path or s.data_dir / "eval" / "golden_set.json").read_text())["queries"]

    def run_system(name: str, query: str) -> list[str]:

        # full pipeline incl. filter extraction + reflection
        # run the graph-based agent for the query
        if name == "agent":    
            return [r.boot.id for r in agent.run(query=query, top_k=10).get("results", [])]
        
        tools = {"keyword": ["keyword"], "semantic": ["semantic"], "hybrid": ["keyword", "semantic"]}[name]
        # engine.run executes the retrieval plan with the specified tools and top_k
        # Execute the retrieval plan using the specified tools and top_k

        # Run the retrieval plan and collect the boot IDs from the results
        
        return [r.boot.id for r in engine.run(RetrievalPlan(query=query, tools=tools, top_k=10))]
    

    
    from app.agent.graph import BootSearchAgent
    from app.agent.llm import LLMClient
    agent = BootSearchAgent(engine, LLMClient(s), s)
    llm_client = LLMClient(s)

    systems = systems or ["keyword", "semantic", "hybrid", "agent"]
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

            # print(f"Running system '{name}' for query: {q['query']}" )
            ranked = run_system(name, q["query"])
            #print(f"Ranked results for query '{q['query']}': {ranked}")
            latencies.append((time.perf_counter() - t0) * 1000)
            scores["P@5"].append(precision_at(ranked, rel, 5))
            scores["R@10"].append(recall_at(ranked, rel, 10))
            scores["MRR"].append(mrr(ranked, rel))
            scores["nDCG@10"].append(ndcg_at(ranked, rel, 10))

            # Store the per-query evaluation metrics for the current system
            per_query_rows[q["query"]][f"{name}_P@5"] = round(scores["P@5"][-1], 3) # Precision at 5 for the current query and system
            per_query_rows[q["query"]][f"{name}_R@10"] = round(scores["R@10"][-1], 3) # Recall at 10 for the current query and system
            per_query_rows[q["query"]][f"{name}_MRR"] = round(scores["MRR"][-1], 3) # Mean Reciprocal Rank for the current query and system
            per_query_rows[q["query"]][f"{name}_nDCG@10"] = round(scores["nDCG@10"][-1], 3) # Normalized Discounted Cumulative Gain at 10 for the current query and system

        lat = sorted(latencies)
        report["systems"][name] = {
            **{k: round(statistics.mean(v), 3) for k, v in scores.items()},
            "p50_ms": round(lat[len(lat) // 2], 2),
            "p95_ms": round(lat[min(len(lat) - 1, int(len(lat) * 0.95))], 2),
        }


    report["per_query"] = list(per_query_rows.values())
    return report


if __name__ == "__main__":
    rep = evaluate()
    out = get_settings().data_dir / "eval" / "report.json"
    out.write_text(json.dumps(rep, indent=2))
    #print(to_markdown(rep))
    #print(f"\nPer-query nDCG@10 and full report: {out}")
        
    
