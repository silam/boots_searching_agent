from typing import List, Literal, Optional
from pydantic import BaseModel, Field


Category = Literal["work", "hiking", "western", "chelsea", "rain", "logger"]
SafetyToe = Literal["steel", "composite", "none"]


class ProductImage(BaseModel):
    """One product photo. A boot has many (side, front, back, sole, top, close-ups...)."""
    path: str                      # relative to data/raw/, e.g. images/BOOT-001/01_side_right.png
    view: str = "unknown"          # which angle the photo shows



class Boot(BaseModel):
    """A clean, validated catalog product."""
    id: str
    name: str = Field(min_length=1)
    brand: str
    category: Category
    color: str
    material: str
    price: float = Field(gt=0)
    waterproof: bool
    safety_toe: SafetyToe = "none"
    features: list[str] = []
    description: str
    reviews: list[str] = []
    images: list[ProductImage] = []

    @property
    def image(self) -> str | None:
        """Primary photo (the first one): used for thumbnails and as the default image."""
        return self.images[0].path if self.images else None


class Chunk(BaseModel):
    """A retrievable piece of text. Many chunks -> one boot (chunk-level retrieval,
    product-level results)."""
    chunk_id: str
    boot_id: str
    section: Literal["profile", "description", "reviews"]
    text: str