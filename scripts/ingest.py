import argparse
import sys
from pathlib import Path

# Add the parent directory to the system path to allow imports from the app package
# This allows importing modules from the app package located in the parent directory.
# This is necessary for the import of the transform function from the app.ingestion.pipeline module to work correctly.
# It ensures that the app package can be found even when running this script directly.
sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.embedding.factory import get_embedders
from app.ingestion.pipeline import transform


def main() -> None:
    print("Ingesting data...")

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=str, help="Path to the source file")
    args = ap.parse_args()  


    boots, chunks = transform(args.source)
    print(f"Ingested {len(boots)} boots and {len(chunks)} chunks.")

    text_emb, img_emb = get_embedders()
    store = QdrantStore(s.qdrant_url, s.qdrant_api_key, s.text_collection, s.image_collection)


if __name__ == "__main__":
    main()