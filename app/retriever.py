from app.config import settings
from app.vector_store import VectorStoreUnavailable, search


def retrieve(query: str, limit: int | None = None) -> list[dict]:
    try:
        return search(query, limit or settings.retrieval_top_k)
    except VectorStoreUnavailable:
        return []

