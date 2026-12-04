


from pydantic import BaseModel
from concurrent.futures import ThreadPoolExecutor

from pydantic import BaseModel
from pydantic import ConfigDict

from app.core.models import Chunk, Boot, Filters, RetrievedItem
from app.embedding.base import ImageEmbedder, TextEmbedder
from PIL import Image
from app.retrieval.bm25_index import BM25Index
from app.retrieval.qdrant_store import QdrantStore  

from app.retrieval.qdrant_store import QdrantStore

class SearchEngine:
    def __init__(self, store: QdrantStore, text_embedder: TextEmbedder, image_embedder: ImageEmbedder,
                 catalog: dict[str, Boot],
                 chunks: list[Chunk]):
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
            return self.store.search_text(vec, filters, (k or self.candidate_k) * 3)

        # ------------------------------------------------------------- image retrieval
        # Retrieve items based on image queries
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

        # ------------------------------------------------------------- text-to-image retrieval
        # Retrieve items based on text-to-image queries
        def text_to_image(self, query: str, filters: Filters | None = None, k: int | None = None) -> list[RetrievedItem]:
            if not self.image_embedder.supports_text_to_image:
                return []
            vec = self.image_embedder.embed_text_for_image(query)
            return self.store.search_images(vec, filters, k or self.candidate_k, source="clip_text_to_image",
                                            photos_per_boot=self.photos_per_boot, aggregation=self.image_aggregation)
    
    
    
        # ------------------------------------------------------------- orchestration
        def retrieve(self, plan: RetrievalPlan) -> tuple[dict[str, list[RetrievedItem]], dict[str, float]]:
            """Run the selected retrievers IN PARALLEL (they're I/O + CPU bound and independent).
            Returns (results per tool, latency ms per tool)."""
            jobs = {}
            for tool in plan.tools:
                if tool in ("keyword", "semantic", "text_to_image") and plan.query.strip():
                    jobs[tool] = (getattr(self, tool), plan.query)
                elif tool == "image" and plan.images:
                    jobs[tool] = (self.image, plan.images)
    
            def timed(fn, arg):
                import time
                t0 = time.perf_counter()
                out = fn(arg, plan.filters)
                return out, (time.perf_counter() - t0) * 1000
    
            # Submit all retrieval jobs to the thread pool and collect futures for each tool.
            # Each future will eventually hold the result and latency for its corresponding tool.
            # The results and latencies will be collected once all futures are completed.
            futures = {tool: self._pool.submit(timed, fn, arg) for tool, (fn, arg) in jobs.items()}
            results, latencies = {}, {}
            for tool, fut in futures.items():
                results[tool], latencies[tool] = fut.result()
            return results, latencies






        

class RetrievalPlan(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    query: str = ""
    images: list[Image.Image] = []          # 0..N query photos
    tools: list[str] = ["keyword", "semantic"]
    weights: dict[str, float] = {}
    filters: str = ""
    top_k: int = 8


    