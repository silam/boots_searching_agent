from qdrant_client import QdrantClient, models
import numpy as np
from app.core.models import Boot, Chunk, Filters, ProductImage, RetrievedItem
import uuid

_NS = uuid.UUID("12345678-1234-5678-1234-567812345678")  # Namespace for UUID generation

# QdrantStore is responsible for interacting with the Qdrant vector database.
# It provides methods to upsert chunks of data and manage collections for text and image embeddings.
from typing import Sequence # For type hinting sequences like lists or tuples



def point_id(key: str) -> str:
    # Generate a deterministic UUID based on the given key and the predefined namespace.
    return str(uuid.uuid5(_NS, key))


def boot_payload(boot: Boot) -> dict:
    return {
        "boot_id": boot.id,
        "category": boot.category,
        "color": boot.color,
        "waterproof": boot.waterproof,
        "safety_toe": boot.safety_toe,
        "price": boot.price,
    }

class QdrantStore:
    def __init__(self, qdrant_url: str, qdrant_api_key: str, text_collection: str, image_collection: str):
        self.qdrant_url = qdrant_url
        self.qdrant_api_key = qdrant_api_key
        self.text_collection = text_collection
        self.image_collection = image_collection


        if self.qdrant_url == ":memory:":
            self.client = QdrantClient(location=":memory:") # in-memory Qdrant instance
        elif self.qdrant_url.startswith("path:"):
            self.client = QdrantClient(path=self.qdrant_url.removeprefix("path:"))   # embedded, persisted to disk
        else:
            self.client = QdrantClient(url=self.qdrant_url, api_key=self.qdrant_api_key, timeout=30) # remote Qdrant instance
        
        self.text_collection = text_collection
        self.image_collection = image_collection

    # - Count the number of points in a collection. Returns 0 if the collection does not exist.
    # - Ensure that the necessary Qdrant collections exist, creating them if they do not.
    #   If `recreate` is True, existing collections will be deleted and recreated.  
    # 
    def count(self, collection: str) -> int:
        if not self.client.collection_exists(collection):
            return 0
        return self.client.count(collection, exact=True).count


    def ensure_db_collections(self, text_dim: int, image_dim: int, recreate: bool = False) -> None:
        """Create (or recreate) the text and image collections."""
        for name, dim in ((self.text_collection, text_dim), (self.image_collection, image_dim)):
            if recreate and self.client.collection_exists(name):
                self.client.delete_collection(name)
            if not self.client.collection_exists(name):
                self.client.create_collection(
                    collection_name=name,
                    # embedders return L2-normalised vectors, so cosine is the right metric
                    vectors_config=models.VectorParams(size=dim, distance=models.Distance.COSINE),
                )
    

    def upsert_chunks(self, chunks: Sequence[Chunk], vectors: np.ndarray, boots: dict[str, Boot], batch: int = 256) -> None:
        points = [
            models.PointStruct(
                id=point_id(c.chunk_id),
                vector=v.tolist(),

                # Construct the payload for the chunk, including boot metadata and chunk-specific information
                # The payload combines the boot metadata with the chunk-specific details such as chunk ID, section, and text.
                # This ensures that each chunk carries both its own information and the context of the boot it belongs to.
                # 
                # The boot_payload function extracts the relevant metadata from the boot instance.
                # This metadata is then merged with the chunk-specific information to form the complete payload.
                # ** is Python's dictionary unpacking operator. Inside a {...} literal, **some_dict copies all of that dict's key/value pairs into the new dict.
                # In this case, it merges the boot metadata with the chunk-specific information to form the final payload.
                payload={**boot_payload(boots[c.boot_id]), "chunk_id": c.chunk_id, "section": c.section, "text": c.text}, #
            )
            for c, v in zip(chunks, vectors)
        ]
        for i in range(0, len(points), batch):
            # Upsert the current batch of points into the Qdrant collection.
            # The upsert operation is performed in batches to efficiently handle large numbers of points.
            self.client.upsert(self.text_collection, points=points[i:i + batch], wait=True)


    # ------------------------------------------------------------------ upserts
    #   Functions for upserting chunks and images into Qdrant.
    #   `upsert_chunks` embeds and inserts chunk vectors with their payloads.
    #   `upsert_images` embeds and inserts image vectors with their payloads, ensuring one point per photo.
    def upsert_images(self, pairs: Sequence[tuple[Boot, ProductImage]], vectors: np.ndarray) -> None:
        """One point per photo. The id is derived from (boot, photo path), so re-indexing
        overwrites instead of duplicating; the payload carries the boot's attributes (for
        filters) plus which photo and which view this is."""
        points = [
            models.PointStruct(
                id=point_id(f"img:{b.id}:{im.path}"),
                vector=v.tolist(),
                payload={**boot_payload(b), "path": im.path, "view": im.view,
                         "image_index": next(i for i, x in enumerate(b.images) if x.path == im.path)},
            )
            for (b, im), v in zip(pairs, vectors)
        ]
        self.client.upsert(self.image_collection, points=points, wait=True)

    # ------------------------------------------------------------------ search
    @staticmethod
    def _qfilter(filters: Filters | None) -> models.Filter | None:
        if filters is None or filters.is_empty():
            return None
        must = []
        if filters.category:
            must.append(models.FieldCondition(key="category", match=models.MatchValue(value=filters.category)))
        if filters.color:
            must.append(models.FieldCondition(key="color", match=models.MatchValue(value=filters.color)))
        if filters.waterproof is not None:
            must.append(models.FieldCondition(key="waterproof", match=models.MatchValue(value=filters.waterproof)))
        if filters.safety_toe == "any":
            must.append(models.FieldCondition(key="safety_toe", match=models.MatchExcept(**{"except": ["none"]})))
        elif filters.safety_toe:
            must.append(models.FieldCondition(key="safety_toe", match=models.MatchValue(value=filters.safety_toe)))
        if filters.max_price is not None or filters.min_price is not None:
            must.append(models.FieldCondition(key="price", range=models.Range(lte=filters.max_price,
                                                                              gte=filters.min_price)))
        return models.Filter(must=must)

    def search_text(self, vector: np.ndarray, filters: Filters | None, k: int, over_fetch: int = 3) -> list[RetrievedItem]:
        """Nearest chunks, collapsed to the best chunk per boot."""
        hits = self.client.query_points(self.text_collection, query=vector.tolist(), query_filter=self._qfilter(filters),
                                        limit=k * over_fetch, with_payload=True).points
        best: dict[str, RetrievedItem] = {}
        for h in hits:
            bid = h.payload["boot_id"]
            if bid not in best:
                best[bid] = RetrievedItem(boot_id=bid, score=float(h.score), source="text_vector",
                                          evidence=h.payload.get("text"))
        return list(best.values())[:k]

    def search_images(self, vector: np.ndarray, filters: Filters | None, k: int, source: str = "image_vector",
                      photos_per_boot: int = 3, aggregation: str = "max",
                      exclude_paths: list[str] | None = None) -> list[RetrievedItem]:
        """Nearest photos, grouped by boot. `aggregation` is "max" (best photo) or "mean" (top photos averaged)."""
        qfilter = self._qfilter(filters)
        if exclude_paths:
            exclude = models.Filter(must_not=[models.FieldCondition(key="path", match=models.MatchAny(any=exclude_paths))])
            qfilter = models.Filter(must=(qfilter.must if qfilter else None), must_not=exclude.must_not)
        hits = self.client.query_points(self.image_collection, query=vector.tolist(), query_filter=qfilter,
                                        limit=k * photos_per_boot, with_payload=True).points
        grouped: dict[str, list] = {}
        for h in hits:
            grouped.setdefault(h.payload["boot_id"], []).append(h)
        items = []
        for bid, hs in grouped.items():
            top = hs[:photos_per_boot]
            score = max(h.score for h in top) if aggregation == "max" else sum(h.score for h in top) / len(top)
            items.append(RetrievedItem(boot_id=bid, score=float(score), source=source,
                                       matched_image=top[0].payload.get("path"),
                                       matched_view=top[0].payload.get("view"), image_hits=len(hs)))
        return sorted(items, key=lambda i: i.score, reverse=True)[:k]