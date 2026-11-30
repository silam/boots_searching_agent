from dataclasses import dataclass
from app.core.models import Boot, Chunk

from langchain_text_splitters import RecursiveCharacterTextSplitter

# Define default separators for recursive text splitting. These are used to break text into manageable chunks.
# The separators are tried in order, from the most significant (paragraph breaks) to the least significant (spaces).
# The empty string at the end ensures that any remaining text is captured as a final chunk.
# This list of separators is used by the recursive_split function to determine where to split the text.
SEPARATORS = ["\n\n", "\n", ". ", "; ", ", ", " "]

def recursive_split(
    text: str,
    chunk_size: int,
    overlap: int,
    separators: list[str] | None = None,
) -> list[str]:
    splitters = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=[*(SEPARATORS if separators is None else separators), ""],
        length_function=len,
        keep_separator=True,
    )
    return splitters.split_text(text.strip())

# Profile text into a natural language sentence for embedding and BM25 indexing.
# This function takes a Boot object and converts its structured attributes into a single descriptive sentence.
# Returns:
# - A string containing the natural language description of the boot.
def profile_text(boot: Boot) -> str:
    """Turn structured attributes into a sentence. Embedding models and BM25 both
    benefit from seeing attributes as natural language."""
    parts = [
        f"{boot.name} by {boot.brand} (SKU {boot.id})",
        f"{boot.category} boot",
        f"color {boot.color}",
        boot.material,
        "waterproof" if boot.waterproof else "water-resistant only",
        f"{boot.safety_toe} safety toe" if boot.safety_toe != "none" else "soft toe",
        f"price ${boot.price:.2f}",
        "features: " + ", ".join(boot.features),
    ]
    return ". ".join(parts)

# Chunk a boot into smaller pieces for indexing or processing
# Returns a list of Chunk objects representing the boot's profile, description, and reviews split into manageable pieces.
# Parameters:
# - boot: The Boot object to be chunked.
# - chunk_size: The maximum size of each chunk.
# - overlap: The number of characters to overlap between consecutive chunks.
# Returns:
# - A list of Chunk objects containing the split text of the boot's profile, description, and reviews.
def chunk_boot(boot: Boot, chunk_size: int = 320, overlap: int = 60) -> list[Chunk]:
    chunks: list[Chunk] = []
    sections = {
        "profile": profile_text(boot),
        "description": boot.description,
        "reviews": "\n".join(boot.reviews),
    }
    for section, text in sections.items():
        for i, piece in enumerate(recursive_split(text, chunk_size, overlap)):
            # Create a Chunk object for each piece of text and add it to the list of chunks.
            # The chunk_id is constructed using the boot's ID, the section name, and the index of the piece.
            # The text of the chunk is the piece obtained from recursive_split.
            chunks.append(Chunk(chunk_id=f"{boot.id}:{section}:{i}", boot_id=boot.id, section=section, text=piece))
    return chunks
    