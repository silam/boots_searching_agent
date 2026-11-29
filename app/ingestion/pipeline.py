
from pathlib import Path
import sys

from app.ingestion.loaders import loader_for
from app.core.models import Boot, Chunk

sys.path.append(str(Path(__file__).resolve().parent.parent))

# Add the parent directory to the system path to allow imports from the app package
# This ensures that the app package can be found even when running this script directly.    
def transform(source: str | Path | None = None) -> tuple[list[Boot], list[Chunk]]:
    """Extract + Transform, and persist processed artifacts. No embeddings needed."""
   

    raw = loader_for(source).load()
    print(raw)
    # Transform raw data into Boot instances
    # Transform raw data into Chunk instances
    boots = [Boot(**b) for b in raw]
    chunks=[]

    return boots, chunks


    #boots, rejected = clean_catalog(raw, image_root=settings.raw_dir if is_local else None)

    #chunks = [c for b in boots for c in chunk_boot(b, settings.chunk_size, settings.chunk_overlap)]
