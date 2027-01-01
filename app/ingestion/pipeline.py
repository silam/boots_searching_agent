import json
import io
import logging
from pathlib import Path
import sys

from PIL import Image
from qdrant_client import models
from app.retrieval.qdrant_store import QdrantStore
from typing import Any

from app.ingestion.loaders import loader_for
from app.ingestion.chunking import chunk_boot
from app.core.config import Settings, get_settings
from app.core.image_storage import list_s3_images, read_image, validate_image_settings
from app.core.models import Boot, Chunk
from app.embedding.base import ImageEmbedder, TextEmbedder

logger = logging.getLogger(__name__)

# Add the parent directory to the system path to allow imports from the app package
# This ensures that the app package can be found even when running this script directly.    
# This is necessary for the import of the loader_for function from the app.ingestion.loaders module to work correctly.
sys.path.append(str(Path(__file__).resolve().parent.parent))

# Add the parent directory to the system path to allow imports from the app package
# This ensures that the app package can be found even when running this script directly.  
# transform function will handle the ETL process for the boots data.
# It extracts raw boot data, transforms it into structured Boot and Chunk instances, and persists the processed artifacts.
def transform(source: str | Path | None = None) -> tuple[list[Boot], list[Chunk]]:
    """Extract + Transform, and persist processed artifacts. No embeddings needed."""
   
    settings = get_settings()

    raw = loader_for(source or settings.raw_dir / "catalog.json").load()
    #print(raw)
    # Transform raw data into Boot instances
    # Transform raw data into Chunk instances
    boots = [Boot(**b) for b in raw]
    chunks = [c for b in boots for c in chunk_boot(b, settings.chunk_size, settings.chunk_overlap)]
    
    return boots, chunks



def index(settings: Settings, store: QdrantStore, text_emb: TextEmbedder, img_emb: ImageEmbedder,
          boots: list[Boot], chunks: list[Chunk], recreate: bool = False) -> None:
    
    """LOAD step: embed and upsert into Qdrant."""

    catalog = {b.id: b for b in boots}
    store.ensure_db_collections(text_emb.dim, img_emb.dim, recreate=recreate)
    vectors = text_emb.embed_texts([c.text for c in chunks])

    # print(f"{vectors}")
    #     [[-0.11903843  0.0325057   0.02893499 ... -0.11590084  0.01579649
    #    0.02213233]
    #  [-0.08631092  0.05570586  0.05205665 ... -0.08783209  0.08814284
    #    0.02146559]
    #  [-0.05666796 -0.07204073  0.07055373 ... -0.16583885 -0.03575443
    #    0.07305083]


    store.upsert_chunks(chunks, vectors, catalog)

    n_images = index_images(settings, store, img_emb, boots)

    #print(f"Indexed {len(chunks)} chunks.")

def index_images(settings: Settings, store: QdrantStore, img_emb: ImageEmbedder, boots: list[Boot],
                 batch_size: int = 32) -> int:
    """Embed EVERY photo of every boot and store one Qdrant point per photo.

    A boot with 9 photos becomes 9 points that share the same boot_id payload. At query time
    the search groups points by boot_id and scores each boot by its best-matching photo
    (MaxSim), so a photo of a sole finds the boot whose sole view looks like it.
    """
    validate_image_settings(settings)
    all_pairs = [(b, im) for b in boots for im in b.images]
    if settings.image_storage == "s3":
        available = list_s3_images(settings)
        pairs = [(b, im) for b, im in all_pairs if im.path in available]
        missing = [im.path for _, im in all_pairs if im.path not in available]
        if missing:
            logger.warning("Skipping %d missing S3 catalog images; examples: %s",
                           len(missing), ", ".join(missing[:5]))
        if all_pairs and not pairs:
            raise ValueError("No catalog images were found in the configured S3 bucket")
    else:
        pairs = [(b, im) for b, im in all_pairs if (settings.raw_dir / im.path).is_file()]
    for i in range(0, len(pairs), batch_size):
        batch = pairs[i:i + batch_size]
        imgs = []
        for _, im in batch:
            with Image.open(io.BytesIO(read_image(settings, im.path))) as f:
                # Open the image file and convert it to RGB format before appending to the list
                # Convert the image to RGB to ensure consistency in color channels
                # This ensures that all images have three color channels (R, G, B) regardless of their original format.
                # Convert the image to RGB format before appending to the list
                imgs.append(f.convert("RGB"))          # load fully, then close the file handle
        store.upsert_images(batch, img_emb.embed_images(imgs))
    return len(pairs)
