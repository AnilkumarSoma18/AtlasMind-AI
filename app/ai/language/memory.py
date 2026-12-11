"""Shared Qdrant vector memory operations for RAG document indexing and retrieval."""

import uuid
from typing import List, Optional

from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

from app.database.core import get_qdrant_client

COLLECTION_NAME = "atlasmind_memory"
_embedding_model: Optional[SentenceTransformer] = None


def get_embedding_model() -> SentenceTransformer:
    """Lazily load and cache the local sentence-transformer embedding model."""
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedding_model


def init_qdrant() -> None:
    """Ensure the default RAG collection exists in Qdrant."""
    qdrant = get_qdrant_client()
    try:
        collections = qdrant.get_collections().collections
        if not any(c.name == COLLECTION_NAME for c in collections):
            qdrant.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE),
            )
    except Exception as exc:
        print(f"Error initializing Qdrant: {exc}")


def _chunk_text(text: str, chunk_size: int = 500) -> List[str]:
    """Split text by paragraphs first, falling back to fixed-size word chunks."""
    paragraphs = [c.strip() for c in text.split("\n\n") if len(c.strip()) > 20]
    if paragraphs:
        return paragraphs
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    return [cleaned[i : i + chunk_size] for i in range(0, len(cleaned), chunk_size)]


def store_document(text: str, source: str) -> int:
    """Embed and upsert document chunks into Qdrant."""
    init_qdrant()
    qdrant = get_qdrant_client()
    encoder = get_embedding_model()

    chunks = _chunk_text(text)
    points = []
    for chunk in chunks:
        vector = encoder.encode(chunk).tolist()
        points.append(
            PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload={"text": chunk, "source": source},
            )
        )

    if points:
        qdrant.upsert(collection_name=COLLECTION_NAME, points=points)
    return len(points)


def search_memory(query: str, top_k: int = 3) -> List[str]:
    """Retrieve the top-k semantically similar text chunks from Qdrant."""
    init_qdrant()
    qdrant = get_qdrant_client()
    encoder = get_embedding_model()

    query_vector = encoder.encode(query).tolist()
    response = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k,
    )
    return [hit.payload["text"] for hit in response.points if hit.payload and "text" in hit.payload]


def get_memory_stats() -> dict:
    """Return total stored vector count across Qdrant collections."""
    try:
        qdrant = get_qdrant_client()
        collections = qdrant.get_collections().collections
        total_points = 0
        for col in collections:
            info = qdrant.get_collection(col.name)
            total_points += info.points_count or 0
        return {"collections": len(collections), "total_vectors": total_points}
    except Exception:
        return {"collections": 0, "total_vectors": 0}
