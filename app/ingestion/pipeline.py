
from pathlib import Path
import sys

from app.ingestion.loaders import loader_for
from app.ingestion.chunking import chunk_boot
from app.core.config import get_settings
from app.core.models import Boot, Chunk

# Add the parent directory to the system path to allow imports from the app package
# This ensures that the app package can be found even when running this script directly.    
# This is necessary for the import of the loader_for function from the app.ingestion.loaders module to work correctly.
sys.path.append(str(Path(__file__).resolve().parent.parent))

# Add the parent directory to the system path to allow imports from the app package
# This ensures that the app package can be found even when running this script directly.    
def transform(source: str | Path | None = None) -> tuple[list[Boot], list[Chunk]]:
    """Extract + Transform, and persist processed artifacts. No embeddings needed."""
   
    settings = get_settings()

    raw = loader_for(source).load()
    print(raw)
    # Transform raw data into Boot instances
    # Transform raw data into Chunk instances
    boots = [Boot(**b) for b in raw]
    chunks = [c for b in boots for c in chunk_boot(b, settings.chunk_size, settings.chunk_overlap)]
    
    return boots, chunks

