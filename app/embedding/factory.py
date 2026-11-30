

from pathlib import Path
import sys

from app.embedding.base import TextEmbedder, ImageEmbedder
from app.core.config import get_settings

# Add the parent directory to the system path to allow imports from the app package
# This ensures that the app package can be found even when running this script directly.    
# This is necessary for the import of the TextEmbedder and ImageEmbedder classes from the app.embedding.base module to work correctly.
sys.path.append(str(Path(__file__).resolve().parent.parent))

def get_embedders() -> tuple[TextEmbedder, ImageEmbedder]:
    s = get_settings()
    if s.embedding_backend == "clip":
        from app.embedding.clip import OpenClipImageEmbedder, SentenceTransformerTextEmbedder
        return SentenceTransformerTextEmbedder(s.text_model), OpenClipImageEmbedder(s.clip_model, s.clip_pretrained)

    from app.embedding.lite import ColorShapeImageEmbedder, HashingTextEmbedder

    return HashingTextEmbedder(), ColorShapeImageEmbedder()