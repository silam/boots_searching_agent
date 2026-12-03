




from typing import Any
from app.agent.llm import LLMClient

from torch import chunk

from app.core.config import Settings

from app.core.models import Boot, Chunk
from app.embedding.base import TextEmbedder, ImageEmbedder
from app.retrieval.qdrant_store import QdrantStore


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
        graph = {}
        for boot_id, boot in self.engine.catalog.items():
            graph[boot_id] = {
                "boot": boot,
                "chunks": [chunk for chunk in self.engine.chucks if chunk.boot_id == boot_id]
            }
        return graph

