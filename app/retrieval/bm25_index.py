


import re
from rank_bm25 import BM25Okapi

from app.core.models import Chunk, RetrievedItem


STOPWORDS = {
    "a", "an", "the", "and", "or", "for", "with", "of", "to", "in", "on", "at", "by", "is", "it",
    "this", "that", "my", "me", "i", "you", "are", "be", "boot", "boots", "want", "need", "looking",
    "show", "find", "some", "any", "good", "best", "pair",
}

# Regular expression for tokenizing text into words (alphanumeric and hyphenated words)
# Compile the regular expression for tokenization once for efficiency
# This pattern matches words consisting of lowercase letters and digits, optionally separated by hyphens.
# Example matches: "word", "word-word", "word123", "123word"
_TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

# Stem a token to its base form using a simple suffix stripping heuristic.
# This function is used to normalize tokens for indexing and querying in the BM25 index.
# The stemming helps to reduce different forms of a word to a common base form, improving recall in search queries.
# Args:
#     token: The input token to be stemmed.
# Returns:
#     The stemmed token.
# example of stemming:
#     stem("boots") -> "boot"
#     stem("slipping") -> "slip"
def stem(token: str) -> str:
    """Tiny, conservative suffix stripper (a real system would use Snowball/Porter).
    Must be applied identically to documents and queries."""
    if len(token) > 4 and token.endswith("ies"):  # e.g., "ponies" -> "pony"
        return token[:-3] + "y"  # e.g., "ponies" -> "pony"
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"): # e.g., "boots" -> "boot"
        return token[:-1]
    if len(token) > 6 and token.endswith("ing"): # e.g., "slipping" -> "slip"
        return token[:-3]
    return token


# Tokenize a text string into a list of normalized tokens.
# This function applies lowercasing, stopword removal, and stemming.
# Hyphenated words are split into individual components as well.
# Args:
#     text: The input text string to be tokenized.
# Returns:
#     A list of normalized tokens extracted from the input text.
# Example:
#     tokenize("slip-resistant boots") -> ["slip", "resistant", "boot"]
# Note that stopwords are removed and tokens are stemmed.
# example of stemming:
#     stem("boots") -> "boot"
#     stem("slipping") -> "slip"
def tokenize(text: str) -> list[str]:
    out: list[str] = []
    for tok in _TOKEN.findall(text.lower()):
        if tok in STOPWORDS:
            continue
        out.append(stem(tok))
        if "-" in tok:  # "slip-resistant" -> also "slip", "resistant"
            out.extend(stem(p) for p in tok.split("-") if p not in STOPWORDS)
    return out

class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.bm25 = BM25Okapi([tokenize(c.text) for c in chunks], k1=k1, b=b)

    def search(self, query: str, limit: int, filters: Filters | None = None, catalog=None) -> list[RetrievedItem]:
        q = tokenize(query)
        
        
        if not q:
            return []

        
        scores = self.bm25.get_scores(q)
        best: dict[str, RetrievedItem] = {}

        # Iterate over chunks sorted by BM25 score in descending order
        # Keep track of the best retrieved items by boot_id to avoid duplicates
        # Stop once we have collected enough items to satisfy the limit
        for idx in scores.argsort()[::-1]:
            score = float(scores[idx])
            if score <= 0:
                break
            c = self.chunks[idx]
            # BM25 lives outside Qdrant, so filters are applied here (post-filter)
            if filters and catalog is not None and not filters.matches(catalog[c.boot_id]):
                continue
            if c.boot_id not in best:
                best[c.boot_id] = RetrievedItem(boot_id=c.boot_id, score=score, source="bm25", evidence=c.text)
            if len(best) >= limit:
                break
        return list(best.values())
