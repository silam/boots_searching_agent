from qdrant_client import QdrantClient, models
import numpy as np
from app.core.models import Boot, Chunk, ProductImage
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
                payload={**boot_payload(boots[c.boot_id]), "chunk_id": c.chunk_id, "section": c.section, "text": c.text},
            )
            for c, v in zip(chunks, vectors)
        ]
        for i in range(0, len(points), batch):
            # Upsert the current batch of points into the Qdrant collection.
            # The upsert operation is performed in batches to efficiently handle large numbers of points.
            self.client.upsert(self.text_collection, points=points[i:i + batch], wait=True)