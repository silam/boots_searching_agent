




from typing import Any

from huggingface_hub import Agent
from app.agent.llm import LLMClient, LLMUsage
from langgraph.graph import END, StateGraph

from torch import chunk

from app.core.config import Settings

from app.core.models import Boot, Chunk, Filters
from app.embedding.base import TextEmbedder, ImageEmbedder
from app.retrieval.qdrant_store import QdrantStore
from app.guardrails.input_guard import check_query
from app.retrieval.search_engine import SearchEngine, RetrievalPlan


class AgentState:
    def __init__(self):
        self.query: str | None = None
        self.images: list[any] | None = None
        self.mode : str | None = None
        self.blocked: bool | None = None
        self.safe_query: str | None = None  
        self.answer: str | None = None
        self.allowed: bool | None = None
        self.results: list[Chunk] | None = None
        


        self.current_boot: Boot | None = None
        self.current_chunk: Chunk | None = None     
        self.results: list[Chunk] | None = None
        self.error: str | None = None
        self.metadata: dict[str, Any] | None = None
        self.timestamp: float | None = None
        self.page: int | None = None
        self.limit: int | None = None
        self.sort_by: str | None = None
        self.filters: dict[str, Any] | None = None
        self.sort_order: str | None = None
        self.total_results: int | None = None
        self.execution_time: float | None = None
        self.success: bool | None = None
        self.query_embedding: list[float] | None = None




class BootSearchAgent:
    def __init__(self, engine: SearchEngine, llm: LLMClient, settings: Settings):
        self.engine = engine
        self.llm = llm
        self.settings = settings


        self.graph = self._build_graph()


    # Validates the input query and updates the state with the allowed status and sanitized query.
    def input(self, state: AgentState)->AgentState:

        check = check_query(state.get("query",""), self.settings.max_query_length)
        
        if not check.allowed:
            return {"blocked": True, "safe_query": check.text, "results": [],
                    "answer": "Sorry, I can only help with finding boots. Please describe what you're looking for."}
        else:
            return {"blocked": False, "safe_query": check.text, "results": [], "answer": ""}


    # --------------------------------------------------------------------------------------------------------
    # Retrieves relevant chunks from the search engine based on the query and updates the state accordingly.
    def retrieve(self, state: AgentState) -> AgentState:
        plan = RetrievalPlan(query=state["query"], images=state.get("images") or [], tools=state["tools"],
                             weights=state["weights"], filters=state["filters"], top_k=state.get("top_k", 8))

        raw, latencies = self.engine.retrieve(plan)
        results = self.engine.fuse(raw, plan)
        counts = {k: len(v) for k, v in raw.items()}
        return {
                    "results": results, 
                    "retriever_counts": counts, 
                    "attempts": state.get("attempts", 0) + 1
               }


        return state


    def generate(self, state: AgentState) -> AgentState:
        return state


    def output(self, state: AgentState) -> AgentState:
        return state


    
    def _build_graph(self):
        g = StateGraph(AgentState)
        g.add_node("input", self.input)
        g.add_node("retrieve", self.retrieve)
        g.add_node("generate", self.generate)
        g.add_node("output", self.output)

        g.set_entry_point("input")
        g.add_edge("input", "retrieve")
        g.add_edge("retrieve", "generate")
        g.add_edge("generate", "output")
        g.add_edge("output", END) 

        return g.compile()

    # ================================================================ public API
    # Run the agent with the given query, images, and parameters.
    def run(self, query: str = "", images=None, mode: str = "auto", user_filters: Filters | None = None,
            top_k: int = 8, variant: str = "A") -> AgentState:
        return self.graph.invoke({
            "query": query, "images": _as_list(images), "mode": mode, "user_filters": user_filters or Filters(),
            "top_k": top_k, "variant": variant, "trace": [], "usage": LLMUsage(),
        })



def _as_list(images) -> list:
    """Accept None, one PIL image, or a list of them."""
    if images is None:
        return []
    return list(images) if isinstance(images, (list, tuple)) else [images]
