
 
from typing import Any
import statistics
from app.agent.llm import LLMClient, LLMUsage
from app.agent.graph import BootSearchAgent
from app.core.config import get_settings
from app.core.container import get_engine
from app.agent.prompts import format_catalog_context

JUDGE_SYSTEM = """
    You are a strict evaluator of shopping assistants. 
    Score the answer using only the CONTEXT.

    Return JSON only: {"faithfulness": 1-5, "relevancy": 1-5, "reason": "<one sentence explanation>"}

    faithfulness: 5 = every product, price and feature claim appears in CONTEXT; 1 = invented facts.

    relevancy:    5 = directly answers the shopper's request with fitting products; 1 = off-topic.

"""

if __package__ in (None, ""):
    # Add the project root to the system path for module resolution
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import sys
    from pathlib import Path

# Judge function uses the LLM to evaluate the faithfulness and relevance of answers based on the context.
def judge(llm: LLMClient, query: str, context: str, answer: str, usage: LLMUsage) -> dict | None:
    
    # Judge the answer based on the query, context, and answer using the LLM.
    # Construct the prompt for the LLM with the query, context, and answer.
    # The prompt includes the query, the context derived from catalog search results, and the answer to be judged.
    # Call the complete method to get the LLM's response as text.
    # Get the LLM's response as text.
    # If the response is empty, return None.
    return llm.complete_json(

        JUDGE_SYSTEM,
        f"QUERY: {query}\nCONTEXT:\n{context}\nANSWER:\n{answer}", 
        usage
    )

# Try using RAGAS to evaluate the faithfulness and relevance of answers.
def try_ragas(rows: list[dict]) -> dict | None:
    try:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import Faithfulness, answer_relevance
    except ImportError:
        return None


    ds = Dataset.from_list([{"question": r["query"], 
                             "answer": r["answer"], 
                             "contexts": [r["context"]]} for r in rows])

    return (
        evaluate(ds, metrics=[Faithfulness(), answer_relevance()])
                .to_pandas().mean(numeric_only=True).to_dict()
    )   

# Main function to run the evaluation using the LLM and optionally RAGAS.
def main() -> None:
    s = get_settings()
    engine = get_engine()

    llm = LLMClient(s)
    agent = BootSearchAgent(engine, llm, s)


    import json

    golden = json.loads((s.data_dir / "eval" / "golden_set.json").read_text())["queries"]
    usage = LLMUsage()

    report = {}

    for variant in ("A", "B"):
        rows = []
        for q in golden:
            out = agent.run(q["query"], variant=variant, top_k=5)
            answer = out.get("answer", "") if isinstance(out, dict) else str(out)
            #print(f"Query: {q['query']}\nAnswer: {answer}\n")

            # Formats the catalog search results into a compact string suitable for LLM context.
            # Each result contains a boot object and the evidence chunk that matched the query.
            ctx = format_catalog_context(out.get("results", [])[:5])



            row = {
                "query": q["query"],
                "context": ctx,
                "answer": out["answer"],
                "grounded": out.get("grounded", True)
            }

            if llm.available:
                row["judge"] = judge(llm, q["query"], ctx, out["answer"], usage)

                
            rows.append(row)



        summary = {"grounding_pass_rate": round(sum(r["grounded"] for r in rows) / len(rows), 3)}
        print(f"Summary for variant {variant}: {summary}")
        judged = [r["judge"] for r in rows if r.get("judge")]
        print(f"Judged for variant {variant}: {judged}")

        # Example output for reference:
        # Summary for variant A: {'grounding_pass_rate': 1.0}
        # Judged for variant A: [{'faithfulness': 5, 'relevance': 5, 'reason': 'Every price, feature, and use-case claim for the three recommended boots (BOOT-012, BOOT-011, BOOT-016) matches the catalog, and the boots are suitable picks for waterproof hiking on muddy trails.'}, {'faithfulness': 5, 'relevance': 5, 'reason': 'Every product name, SKU, price, material, and waterproof claim in the answer matches the catalog context, and the three boots directly address the black chelsea boot request.'}, {'faithfulness': 5, 'relevance': 5, 'reason': 'All five boots are confirmed as electrical hazard rated, and the prices, composite toes, and waterproof lining claims for BOOT-004, BOOT-007, and BOOT-001 match the CONTEXT exactly.'}]


        if judged:
            summary["faithfulness_avg"] = round(statistics.mean(j["faithfulness"] for j in judged), 2)
            summary["relevancy_avg"] = round(statistics.mean(j["relevancy"] for j in judged), 2)
        print(f"Final summary for variant {variant}: {summary}")
        # Final summary for variant A: {'grounding_pass_rate': 1.0, 'faithfulness_avg': 5, 'relevancy_avg': 4.75}
        # Final summary for variant B: {'grounding_pass_rate': 1.0, 'faithfulness_avg': 4.75, 'relevancy_avg': 4.5}


        if (ragas := try_ragas(rows)) is not None:
            summary["ragas"] = ragas
            print(f"RAGAS for variant {variant}: {ragas}")

            
        report[variant] = {"summary": summary, "rows": rows}
        print(f"Variant {variant}: {summary}")

if __name__ == "__main__":
    main()