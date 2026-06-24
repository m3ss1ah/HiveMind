import uuid
from typing import List, Dict, Any, Optional

from loguru import logger
from qdrant_client import QdrantClient as RealQdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

from backend.config import settings

# Embedding dimension from Gemini text-embedding-004
VECTOR_SIZE = 768


class QdrantManager:
    """
    Manages the Qdrant vector store with an in-memory fallback that implements
    cosine-similarity search so the app works without Docker containers.
    """

    def __init__(self):
        self.is_mock = False
        try:
            self.client = RealQdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
            self.client.get_collections()  # lightweight connectivity check
            logger.info("✓  Connected to Qdrant Vector Database.")
        except Exception as e:
            logger.warning(f"Qdrant unavailable ({type(e).__name__}). Using in-memory vector store.")
            self.is_mock = True
            self.client = None
            self._store: Dict[str, List[Dict[str, Any]]] = {}

    # ------------------------------------------------------------------
    # Collection management
    # ------------------------------------------------------------------
    def ensure_collection(self, name: str, vector_size: int = VECTOR_SIZE) -> bool:
        """Create the collection only if it doesn't already exist."""
        if self.is_mock:
            if name not in self._store:
                self._store[name] = []
                logger.info(f"[MOCK·QDRANT] Created collection '{name}' ({vector_size}d).")
            return True

        try:
            existing = [c.name for c in self.client.get_collections().collections]
            if name not in existing:
                self.client.create_collection(
                    collection_name=name,
                    vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
                )
                logger.info(f"Created Qdrant collection '{name}'.")
            return True
        except Exception as e:
            logger.error(f"ensure_collection failed: {e}")
            return False

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------
    def upsert(self, collection_name: str, points: List[Dict[str, Any]]) -> bool:
        """
        Upsert vectors.  Accepts dicts with keys: id (optional), vector, payload.
        """
        if self.is_mock:
            if collection_name not in self._store:
                self._store[collection_name] = []
            for p in points:
                self._store[collection_name].append({
                    "id": p.get("id") or str(uuid.uuid4()),
                    "vector": p["vector"],
                    "payload": p["payload"],
                })
            logger.info(f"[MOCK·QDRANT] Upserted {len(points)} vectors → '{collection_name}'.")
            return True

        try:
            qdrant_points = [
                PointStruct(
                    id=p.get("id") or str(uuid.uuid4()),
                    vector=p["vector"],
                    payload=p["payload"],
                )
                for p in points
            ]
            self.client.upsert(collection_name=collection_name, points=qdrant_points)
            return True
        except Exception as e:
            logger.error(f"Qdrant upsert failed: {e}")
            return False

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------
    def search(
        self,
        collection_name: str,
        query_vector: List[float],
        query_filter: Optional[Any] = None,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Cosine-similarity search.  The mock path implements the same maths
        in pure Python so results are meaningful even without Qdrant running.
        """
        if self.is_mock:
            return self._mock_search(collection_name, query_vector, query_filter, limit)

        try:
            res = self.client.query_points(
                collection_name=collection_name,
                query=query_vector,
                query_filter=query_filter,
                limit=limit,
            )
            return [
                {"id": r.id, "score": r.score, "payload": r.payload}
                for r in res.points
            ]
        except Exception as e:
            logger.error(f"Qdrant search failed: {e}")
            return []

    # ------------------------------------------------------------------
    # Mock helpers
    # ------------------------------------------------------------------
    def _mock_search(
        self,
        collection_name: str,
        query_vector: List[float],
        query_filter: Optional[Any],
        limit: int,
    ) -> List[Dict[str, Any]]:
        collection = self._store.get(collection_name, [])
        if not collection:
            return []

        scored = []
        for item in collection:
            # Apply filter (supports Qdrant Filter objects with .must conditions)
            if query_filter and not self._matches_filter(item["payload"], query_filter):
                continue
            score = self._cosine(query_vector, item["vector"])
            scored.append({"id": item["id"], "score": score, "payload": item["payload"]})

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:limit]

    @staticmethod
    def _cosine(a: List[float], b: List[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        na = sum(x * x for x in a) ** 0.5
        nb = sum(y * y for y in b) ** 0.5
        return dot / (na * nb) if na and nb else 0.0

    @staticmethod
    def _matches_filter(payload: dict, qf: Any) -> bool:
        """Evaluate a Qdrant-style Filter object against a payload dict."""
        if not hasattr(qf, "must"):
            return True
        for cond in qf.must:
            key = getattr(cond, "key", None)
            match_obj = getattr(cond, "match", None)
            if key and match_obj:
                expected = getattr(match_obj, "value", None)
                if payload.get(key) != expected:
                    return False
        return True


qdrant_manager = QdrantManager()
