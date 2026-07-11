from functools import lru_cache
from typing import Any

from qdrant_client import QdrantClient, models
from sentence_transformers import SentenceTransformer

from app.config import settings


class VectorStoreUnavailable(RuntimeError):
    pass


@lru_cache
def embedder() -> SentenceTransformer:
    return SentenceTransformer(settings.embedding_model)


@lru_cache
def client() -> QdrantClient:
    return QdrantClient(url=settings.qdrant_url, timeout=5)


def embed(texts: list[str], kind: str) -> list[list[float]]:
    prefixed = [f"{kind}: {text}" for text in texts]
    return embedder().encode(prefixed, normalize_embeddings=True).tolist()


def ensure_collection(vector_size: int) -> None:
    names = {item.name for item in client().get_collections().collections}
    if settings.qdrant_collection not in names:
        client().create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
        )


def upsert(points: list[dict[str, Any]]) -> None:
    if not points:
        return
    vectors = embed([point["payload"]["text"] for point in points], "passage")
    ensure_collection(len(vectors[0]))
    client().upsert(
        collection_name=settings.qdrant_collection,
        points=[models.PointStruct(id=p["id"], vector=v, payload=p["payload"]) for p, v in zip(points, vectors, strict=True)],
        wait=True,
    )


def search(query: str, limit: int) -> list[dict[str, Any]]:
    try:
        response = client().query_points(
            collection_name=settings.qdrant_collection,
            query=embed([query], "query")[0],
            limit=limit,
            with_payload=True,
        )
    except Exception as exc:
        raise VectorStoreUnavailable("Qdrant lub kolekcja dokumentów jest niedostępna") from exc
    return [{"id": str(hit.id), "score": float(hit.score), **(hit.payload or {}), "metadata": hit.payload or {}} for hit in response.points]

