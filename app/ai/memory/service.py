"""User-scoped semantic memory service backed by the shared Qdrant singleton."""

import uuid
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.ai.language.memory import get_embedding_model
from app.database.core import get_qdrant_client


class MemoryService:
    """Stores and retrieves per-user semantic memories in Qdrant."""

    async def store_memory(self, user_id: str, content: str):
        encoder = get_embedding_model()
        client = get_qdrant_client()

        collection_name = f"user_memory_{user_id}"
        collections = client.get_collections().collections
        if not any(c.name == collection_name for c in collections):
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE),
            )

        vector = encoder.encode(content).tolist()
        point_id = str(uuid.uuid4())

        client.upsert(
            collection_name=collection_name,
            points=[PointStruct(id=point_id, vector=vector, payload={"content": content})],
        )
        return {"status": "success", "message": "Memory stored.", "id": point_id}

    async def retrieve_memory(self, user_id: str, query: str):
        encoder = get_embedding_model()
        client = get_qdrant_client()

        collection_name = f"user_memory_{user_id}"
        collections = client.get_collections().collections
        if not any(c.name == collection_name for c in collections):
            return {"status": "success", "memories": []}

        vector = encoder.encode(query).tolist()
        response = client.query_points(
            collection_name=collection_name,
            query=vector,
            limit=5,
        )
        memories = [
            hit.payload["content"]
            for hit in response.points
            if hit.payload and "content" in hit.payload
        ]
        return {"status": "success", "memories": memories}
