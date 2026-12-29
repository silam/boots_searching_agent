




from time import time
import time
from typing import Any, TypedDict
import base64
import io

from PIL import Image
from app.agent.llm import LLMClient, LLMUsage
from langgraph.graph import END, StateGraph

from app.core.config import Settings

from app.core.models import Boot, Chunk, Filters
from app.embedding.base import TextEmbedder, ImageEmbedder
from app.retrieval.qdrant_store import QdrantStore
from app.guardrails.input_guard import check_query
from app.guardrails.output_guard import check_grounding
from app.retrieval.search_engine import SearchEngine, RetrievalPlan
from app.agent.prompts import ANSWER_SYSTEM, QUERY_UNDERSTANDING_SYSTEM, format_catalog_context
from app.agent.query_parser import parse_query

class AgentState(TypedDict, total=False):
    # LangGraph builds its state channels from these class-level annotations; keys not
    # declared here are dropped from the input and never reach the nodes.
    query: str
    images: list[Any]
    mode: str
    user_filters: Filters
    top_k: int
    variant: str
    trace: list
    usage: LLMUsage
    tools: list[str]
    weights: dict[str, float]
    filters: Any
    blocked: bool
    safe_query: str
    search_text: str
    intent: str
    relaxed: list[str]
    clarifying_question: str | None
    understood_by: str
    answer: str
    grounded: bool
    grounding_issues: list[str]
    results: list
    retriever_counts: dict[str, int]
    attempts: int




class BootSearchAgent:
    def __init__(self, engine: SearchEngine, llm: LLMClient, settings: Settings):
        self.engine = engine
        self.llm = llm
        self.settings = settings


        self.graph = self._build_graph()


    # Validates the input query and updates the state with the allowed status and sanitized query.
    def input(self, state: AgentState)->AgentState:
        # print("Input state:", state)
        t0 = time.perf_counter() # Record the start time for tracing the input validation process
        check = check_query(state.get("query",""), self.settings.max_query_length)
        
        if not check.allowed:
            return {
                        "blocked": True, "safe_query": check.text, "results": [],
                        "answer": "Sorry, I can only help with finding boots. Please describe what you're looking for.",
                        "trace": _trace(state, "guard_input", t0, allowed=False, risk=check.risk_score, reasons=check.reasons)

                    }
        else:
            return {"blocked": False, "safe_query": check.text,
                    "trace": _trace(state, "guard_input", t0, allowed=True, risk=check.risk_score, pii_redacted=check.pii_found)
                    }

            

    # ================================================================ understanding
    # Understand node: parse and interpret the user's query to determine search intent and filters
    def understand(self, state: AgentState) -> AgentState:
        # print("Understand state:", state)
        # Extract relevant information from the state for query understanding
        query, images, mode = state["safe_query"], state.get("images") or [], state.get("mode", "auto")
        
        
        # Initialize usage tracking for the LLM
        usage = state.get("usage") or LLMUsage()

        # Get the list of available tools for the agent to use
        available = self.engine.available_tools()


        parsed = parse_query(query) if query else {"search_text": "", "filters": Filters(), "intent": "visual",
                                                   "needs_clarification": False, "clarifying_question": None}
        understood_by = "rules"
        # Only spend LLM tokens when the agent is choosing the strategy (auto mode) and there is text
        if mode == "auto" and query and self.llm.available:
            # Use the LLM to further interpret the query and potentially refine the parsed result
            data = self.llm.complete_json(QUERY_UNDERSTANDING_SYSTEM, f"<query>{query}</query>", usage)
            if data:
                try:
                    parsed = {
                        "search_text": data.get("search_text") or query,
                        "filters": Filters(**{k: v for k, v in (data.get("filters") or {}).items() if v is not None}),
                        "intent": data.get("intent", "describe"),
                        "needs_clarification": bool(data.get("needs_clarification")),
                        "clarifying_question": data.get("clarifying_question"),
                    }
                    understood_by = "llm"
                except Exception:   # schema violation -> keep the rule-based parse
                    usage.errors.append("LLMSchemaError")

        # Explicit UI filters always override inferred ones
        filters = parsed["filters"].model_copy(update={
            k: v for k, v in (state.get("user_filters") or Filters()).model_dump().items() if v is not None})

        # ---- tool selection + weights (the "planning" step)
        if mode == "keyword":
            tools, weights = ["keyword"], {}
        elif mode == "semantic":
            tools, weights = ["semantic"] + (["text_to_image"] if "text_to_image" in available else []), {"text_to_image": 0.5}
        elif mode == "image":
            tools, weights = ["image"], {}
        else:  # auto / hybrid
            tools, weights = [], {}
            if images:
                tools.append("image")
                weights["image"] = 1.5 if query else 1.0      # the photos are the strongest signal
            if query:
                tools += ["keyword", "semantic"]
                if parsed["intent"] == "keyword_lookup":
                    weights.update(keyword=2.0, semantic=0.5)  # SKU / exact term: trust BM25
                if "text_to_image" in available and (parsed["intent"] == "visual" or filters.color):
                    tools.append("text_to_image")
                    weights["text_to_image"] = 0.7
        if mode != "auto":
            understood_by = f"explicit-mode:{mode}" if mode != "hybrid" else understood_by

        return {
            "filters": filters, "search_text": parsed["search_text"] or query, "intent": parsed["intent"],
            "tools": tools, "weights": weights, "usage": usage, "attempts": 0, "relaxed": [],
            "clarifying_question": parsed["clarifying_question"] if parsed["needs_clarification"] and not images else None,
            "understood_by": understood_by,
            
        }
    
    # --------------------------------------------------------------------------------------------------------
    # Retrieves relevant chunks from the search engine based on the query and updates the state accordingly.
    def retrieve(self, state: AgentState) -> AgentState:
        # print("Retrieve state:", state )
        t0 = time.perf_counter()

        plan = RetrievalPlan(query=state["search_text"], 
                             images=state.get("images") or [], 
                             tools=state["tools"],
                             weights=state["weights"], 
                             filters=state["filters"], 
                             top_k=state.get("top_k", 8))

        raw, latencies = self.engine.retrieve(plan)
        results = self.engine.fuse(raw, plan)

        # print(f"Raw retrieval results: {raw}")
        # print(f"Fused retrieval results: {results}")
        # print(f"Retriever counts: {counts}")
        # print(f"Latencies: {latencies}")


        counts = {k: len(v) for k, v in raw.items()}
        return {"results": results, 
                "retriever_counts": counts, 
                "attempts": state.get("attempts", 0) + 1,
                "trace": _trace(state, "retrieve", t0, attempt=state.get("attempts", 0) + 1, per_tool_hits=counts,
                                per_tool_ms={k: round(v, 2) for k, v in latencies.items()}, fused=len(results))}



    # ================================================================ reflection
    # Reflect node: if the search results are unsatisfactory, relax filters and retry
    # The reflect node examines the current state and decides whether to retry with relaxed filters or give up.
    def reflect(self, state: AgentState) -> AgentState:
        # print(f"reflect state: {state}")
        pass

    
    def generate(self, state: AgentState) -> AgentState:
        # print("Generate state:", state)
        results, usage = state["results"], state["usage"]
        # print(f"Results: {results}, Usage: {usage}")
        variant = "A"
        answer = None
        if results and self.llm.available and state["safe_query"]:
            n_photos = len(state.get("images") or [])
            photo_note = f"The shopper also uploaded {n_photos} reference photo(s)." if n_photos else ""
            user_msg = (f"Shopper request: <query>{state['safe_query']}</query>\n"
                        f"{photo_note}\n"
                        f"{format_catalog_context(results[:5])}")
            
            answer = self.llm.complete(ANSWER_SYSTEM.get(variant, ANSWER_SYSTEM["A"]), 
                                       user_msg, 
                                       usage)
            print(f"################## LLM usage after completion: {usage}")
        
        source = "llm" if answer else "template"
        if not answer:
            answer = self.template_answer(state)
        return {"answer": answer.strip()}


    # Output node: ensures the final answer is grounded and reports any grounding issues.
    # This node checks if the generated answer is grounded in the retrieved results.
    # If not, it falls back to the template answer and reports any grounding issues.
    def output(self, state: AgentState) -> AgentState:
        report = check_grounding(state["answer"], state["results"], self.engine.catalog)
        answer = state["answer"] if report.grounded else self.template_answer(state)
        return {"answer": answer, "grounded": report.grounded, "grounding_issues": report.issues}


    def template_answer(self,state: AgentState) -> str:
        """Deterministic, always-grounded answer used when the LLM is off or fails checks."""
        results = state.get("results", [])
        if not results:
            return "I couldn't find boots matching that. Try fewer constraints or a different description."
        top = results[:3]
        parts = [f"{r.boot.name} ({r.boot.id}, ${r.boot.price:.2f})" for r in top]
        msg = f"Top matches: {'; '.join(parts)}."
       
        return msg
    
    def _build_graph(self):
        g = StateGraph(AgentState)
        g.add_node("input", self.input)
        g.add_node("retrieve", self.retrieve)
        g.add_node("reflect", self.reflect)
        g.add_node("understand", self.understand)
        g.add_node("generate", self.generate)
        g.add_node("output", self.output)

        g.set_entry_point("input")
        g.add_edge("input", "understand")
        g.add_edge("understand", "retrieve")
        g.add_edge("retrieve", "reflect")
        g.add_edge("reflect", "generate")   
        g.add_edge("generate", "output")
        g.add_edge("output", END) 

        return g.compile()

    # ================================================================ public API
    # Run the agent with the given query, images, and parameters.
    def run(self, query: str = "", images=None, mode: str = "auto", user_filters: Filters | None = None,
            top_k: int = 8, variant: str = "A") -> AgentState:
        
        
        return self.graph.invoke({
            "query": query, 
            "images": _as_list(images), 
            "mode": mode, 
            "user_filters": user_filters or Filters(),
            "top_k": top_k, 
            "variant": variant, 
            "trace": [], "usage": LLMUsage(),
        })



def _as_list(images) -> list:
    """Accept None, one PIL image, or a list of them."""
    if images is None:
        return []
    return list(images) if isinstance(images, (list, tuple)) else [images]


def _to_pil(img) -> Image.Image:
    """Accept a PIL image or a base64 string (optionally a data: URL)."""
    if isinstance(img, Image.Image):
        return img
    data = img.split(",", 1)[1] if img.startswith("data:") else img
    data = "".join(data.split())
    data += "=" * (-len(data) % 4)
    try:
        return Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")
    except Exception as e:
        raise ValueError("image is not valid base64-encoded PNG/JPEG/WEBP data") from e


def _default_tools(state) -> list[str]:
    tools = ["keyword", "semantic"] if state.get("query") else []
    if state.get("images"):
        tools.append("image")
    return tools

# Trace the execution of the agent's nodes.
# This function records the time taken for each node and any additional details.
# It appends the trace information to the existing trace in the agent's state.
# _trace creates a new list containing previous trace entries plus one new entry:

# state.get("trace", []) gets existing entries, or an empty list if there are none.
# "node": node records the node’s name.
# "ms" records elapsed time since t0, in milliseconds, rounded to two decimal places. t0 should come from time.perf_counter().
# The function returns the list; it does not modify state itself.
# old = [{"node": "input"}]
# [*old, {"node": "search"}]
# [{"node": "input"}, {"node": "search"}]
# _trace(state, "search", t0,                                 results=3, strategy="hybrid")
# New entry: {"node": "search", "ms": ...,                    "results": 3, "strategy": "hybrid"}
def _trace(state: AgentState, node: str, t0: float, **detail) -> list[dict]:
    return [
                *state.get("trace", []), # The single * unpacks the existing list into the new list:
                {
                    "node": node, 
                    "ms": round((time.perf_counter() - t0) * 1000, 2), 
                    **detail # Additional details for the trace entry, collects extra keyword arguments into a dictionary. Inside the new entry, **detail unpacks that dictionary
                }
        ]
