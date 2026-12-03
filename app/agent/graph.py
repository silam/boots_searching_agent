




from typing import Any

from huggingface_hub import Agent
from app.agent.llm import LLMClient
from langgraph.graph import StateGraph

from torch import chunk

from app.core.config import Settings

from app.core.models import Boot, Chunk
from app.embedding.base import TextEmbedder, ImageEmbedder
from app.retrieval.qdrant_store import QdrantStore

class AgentState:
    def __init__(self):
        self.query: str | None = None
        self.images: list[any] | None = None
        self.mode : str | None = None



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



class SearchEngine:
    def __init__(self, store: QdrantStore, text_embedder: TextEmbedder, image_embedder: ImageEmbedder,
                 catalog: dict[str, Boot],
                 chucks: list[Chunk]):
        self.store = store
        self.text_embedder = text_embedder 
        self.image_embedder = image_embedder
        self.catalog = catalog
        self.chucks = chucks


class BootSearchAgent:
    def __init__(self, engine: SearchEngine, llm: LLMClient, settings: Settings):
        self.engine = engine
        self.llm = llm
        self.settings = settings


        self.graph = self._build_graph()

    def _build_graph(self) -> dict[str, Any]:
        g = StateGraph(AgentState)

