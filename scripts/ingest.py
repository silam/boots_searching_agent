import argparse
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# Add the parent directory to the system path to allow imports from the app package
# This allows importing modules from the app package located in the parent directory.
# This is necessary for the import of the transform function from the app.ingestion.pipeline module to work correctly.
# It ensures that the app package can be found even when running this script directly.
sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.embedding.factory import get_embedders
from app.ingestion.pipeline import index, transform
from app.retrieval.qdrant_store import QdrantStore
from app.core.config import get_settings




def main() -> None:
    # print("Ingesting data...")

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=str, help="Path to the source file")
    ap.add_argument("--recreate", action="store_true", help="Recreate the collections before indexing")
    args = ap.parse_args()  

    settings = get_settings()

    boots, chunks = transform(args.source)
    # print(f"Ingested {len(boots)} boots and {len(chunks)} chunks.")

    text_emb, img_emb = get_embedders()

    # print(f"{settings.text_collection, settings.image_collection}")

    store = QdrantStore(settings.qdrant_url, settings.qdrant_api_key, settings.text_collection, settings.image_collection)
    index(settings, store, text_emb, img_emb, boots, chunks, recreate=args.recreate)


if __name__ == "__main__":
    main()