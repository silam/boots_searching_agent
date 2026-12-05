import time
from concurrent.futures import ThreadPoolExecutor

from PIL import Image
from pydantic import BaseModel, ConfigDict

from app.core.models import Boot, Chunk, Filters, RetrievedItem
from app.embedding.base import ImageEmbedder, TextEmbedder
from app.retrieval.bm25_index import BM25Index
from app.retrieval.qdrant_store import QdrantStore


class RetrievalPlan(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    query: str = ""
    images: list[Image.Image] = []          # 0..N query photos
    tools: list[str] = ["keyword", "semantic"]
    weights: dict[str, float] = {}
    filters: Filters | None = None
    top_k: int = 8


class FusedItem(BaseModel):
    boot_id: str
    score: float
    sources: list[str]
    evidence: str | None = None
    matched_image: str | None = None
    matched_view: str | None = None


def combine_query_images(per_query: list[list[RetrievedItem]]) -> list[RetrievedItem]:
    """Several photos of the SAME boot: a boot must match every photo, so average its
    scores and keep only boots present in all result lists."""
    common = set.intersection(*(set(i.boot_id for i in items) for items in per_query))
    merged: list[RetrievedItem] = []
    for boot_id in common:
        hits = [next(i for i in items if i.boot_id == boot_id) for items in per_query]
        best = max(hits, key=lambda h: h.score)
        merged.append(best.model_copy(update={"score": sum(h.score for h in hits) / len(hits)}))
    return sorted(merged, key=lambda i: i.score, reverse=True)


class SearchEngine:
    def __init__(self, store: QdrantStore, text_embedder: TextEmbedder, image_embedder: ImageEmbedder,
                 catalog: dict[str, Boot],
                 chunks: list[Chunk],
                 candidate_k: int = 40,
                 rrf_k: int = 60,
                 photos_per_boot: int = 3,
                 image_aggregation: str = "max"):
        self.store = store
        self.text_embedder = text_embedder
        self.image_embedder = image_embedder
        self.catalog = catalog
        self.chunks = chunks
        self.bm25 = BM25Index(chunks)
        self.candidate_k = candidate_k
        self.rrf_k = rrf_k
        self.photos_per_boot = photos_per_boot
        self.image_aggregation = image_aggregation
        self._pool = ThreadPoolExecutor(max_workers=4)

    # ------------------------------------------------------------- individual tools
    def keyword(self, query: str, filters: Filters | None = None, k: int | None = None) -> list[RetrievedItem]:
        return self.bm25.search(query, k or self.candidate_k, filters, self.catalog)

    def semantic(self, query: str, filters: Filters | None = None, k: int | None = None) -> list[RetrievedItem]:
        vec = self.text_embedder.embed_query(query)
        # chunks -> boots aggregation shrinks the list, so over-fetch chunks
        return self.store.search_text(vec, filters, k or self.candidate_k, over_fetch=3)

    def image(self, imgs: Image.Image | list[Image.Image], filters: Filters | None = None, k: int | None = None,
              exclude_paths: list[str] | None = None) -> list[RetrievedItem]:
        imgs = [imgs] if isinstance(imgs, Image.Image) else list(imgs)
        if not imgs:
            return []
        vectors = self.image_embedder.embed_images(imgs)            # one batch for all query photos
        per_query = [
            self.store.search_images(v, filters, k or self.candidate_k, photos_per_boot=self.photos_per_boot,
                                     aggregation=self.image_aggregation, exclude_paths=exclude_paths)
            for v in vectors
        ]
        return per_query[0] if len(per_query) == 1 else combine_query_images(per_query)

    def text_to_image(self, query: str, filters: Filters | None = None, k: int | None = None) -> list[RetrievedItem]:
        if not self.image_embedder.supports_text_to_image:
            return []
        vec = self.image_embedder.embed_text_for_image(query)
        return self.store.search_images(vec, filters, k or self.candidate_k, source="clip_text_to_image",
                                        photos_per_boot=self.photos_per_boot, aggregation=self.image_aggregation)

    # ------------------------------------------------------------- orchestration
    def retrieve(self, plan: RetrievalPlan) -> tuple[dict[str, list[RetrievedItem]], dict[str, float]]:
        """Run the selected retrievers in parallel. Returns (results per tool, latency ms per tool)."""
        jobs = {}
        for tool in plan.tools:
            if tool in ("keyword", "semantic", "text_to_image") and plan.query.strip():
                jobs[tool] = (getattr(self, tool), plan.query)
            elif tool == "image" and plan.images:
                jobs[tool] = (self.image, plan.images)

        def timed(fn, arg):
            t0 = time.perf_counter()
            out = fn(arg, plan.filters)
            return out, (time.perf_counter() - t0) * 1000

        futures = {tool: self._pool.submit(timed, fn, arg) for tool, (fn, arg) in jobs.items()}
        results, latencies = {}, {}
        for tool, fut in futures.items():
            results[tool], latencies[tool] = fut.result()
        return results, latencies

    # ------------------------------------------------------------- fusion
    def fuse(self, raw: dict[str, list[RetrievedItem]], plan: RetrievalPlan) -> list[FusedItem]:
        """Weighted reciprocal-rank fusion of the per-tool rankings into one boot ranking."""
        fused: dict[str, FusedItem] = {}
        for tool, items in raw.items():
            weight = plan.weights.get(tool, 1.0)
            for rank, item in enumerate(items):
                f = fused.setdefault(item.boot_id, FusedItem(boot_id=item.boot_id, score=0.0, sources=[]))
                f.score += weight / (self.rrf_k + rank + 1)
                if tool not in f.sources:
                    f.sources.append(tool)
                f.evidence = f.evidence or item.evidence
                f.matched_image = f.matched_image or item.matched_image
                f.matched_view = f.matched_view or item.matched_view
        return sorted(fused.values(), key=lambda f: f.score, reverse=True)[:plan.top_k]
