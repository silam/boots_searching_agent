from __future__ import annotations

from functools import lru_cache

from app.core.config import get_settings
from app.embedding.factory import get_embedders
from app.ingestion.pipeline import index, transform
from app.retrieval.qdrant_store import QdrantStore
from app.retrieval.search_engine import SearchEngine



@lru_cache
def get_engine() -> SearchEngine:
    s = get_settings()
    text_emb, img_emb = get_embedders()
    store = QdrantStore(s.qdrant_url, s.qdrant_api_key, s.text_collection, s.image_collection)
    source = s.raw_dir / "catalog.json"

    boots, chunks = transform(source)

    n_images = sum(len(b.images) for b in boots)       # one Qdrant point per photo
    index(s, store, text_emb, img_emb, boots, chunks, recreate=True)


    return SearchEngine(store, text_emb, img_emb, {b.id: b for b in boots}, chunks,
                        candidate_k=s.candidate_k)