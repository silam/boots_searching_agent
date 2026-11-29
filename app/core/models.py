from typing import List, Literal, Optional
from pydantic import BaseModel


class Boot(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    price: float
    image_urls: List[str] = []


class Chunk(BaseModel):
    id: str
    boot_id: str
    chunk_id: str
    section: Literal["upper", "sole", "laces", "heel", "other"]
    text: str   # The textual content of the chunk
    metadata: Optional[dict] = None  # Additional metadata for the chunk    
    created_at: Optional[str] = None  # Timestamp for when the chunk was created
    updated_at: Optional[str] = None  # Timestamp for when the chunk was last updated
    deleted_at: Optional[str] = None  # Timestamp for when the chunk was deleted
    version: Optional[int] = None  # Version number for the chunk
    source: Optional[str] = None  # Source of the chunk (e.g., file or URL)
    language: Optional[str] = None  # Language of the chunk's text
    embedding: Optional[List[float]] = None  # Embedding vector for the chunk