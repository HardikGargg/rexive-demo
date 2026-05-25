"""Sentence embedding helper using all-MiniLM-L6-v2 (384-dim)."""

from functools import lru_cache
from typing import List

from sentence_transformers import SentenceTransformer


@lru_cache(maxsize=1)
def _model() -> SentenceTransformer:
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def embed(text: str) -> List[float]:
    """Encode a single string to a 384-dim float list."""
    model = _model()
    return model.encode(text, normalize_embeddings=True).tolist()


def profile_text(domain: str, statement: str, interests: str) -> str:
    return f"{domain}. {statement}. Interests: {interests}"


def fellowship_text(name: str, category: str, domain: str, funder: str, description: str) -> str:
    return f"{name}. {category}. {domain}. {funder}. {description[:500]}"


def venue_text(name: str, field: str, description: str = "") -> str:
    return f"{name}. {field}. {description[:300]}"
