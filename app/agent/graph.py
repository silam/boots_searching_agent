




from typing import Any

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

