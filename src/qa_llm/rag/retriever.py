import logging
from typing import List, Dict, Any

from qa_llm.rag.embedding import Embedder
from qa_llm.rag.vector_store import VectorStore

logger = logging.getLogger(__name__)


class Retriever:

    def __init__(
        self,
        store: VectorStore,
        embedder: Embedder,
        sim_threshold: float = 0.3,
        retrieval_k_multiplier: int = 3
    ):
        self.store = store
        self.embedder = embedder
        self.sim_threshold = sim_threshold
        self.retrieval_k_multiplier = retrieval_k_multiplier

    def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        query_embedding = self.embedder.embed_query(query)
        if not query_embedding:
            logger.warning("[Retriever] query embedding 실패")
            return []

        retrieval_k = max(top_k * self.retrieval_k_multiplier, top_k)

        try:
            results = self.store.query(
                query_embedding=query_embedding,
                top_k=retrieval_k
            )
        except Exception as e:
            logger.error(f"[Retriever] 벡터 검색 실패: {e}")
            return []

        if not results:
            return []

        documents = results.get("documents") or []
        distances = results.get("distances") or []
        ids = results.get("ids") or []
        metadatas = results.get("metadatas") or []

        if documents and isinstance(documents[0], list):
            documents = documents[0]
            distances = distances[0] if distances else []
            ids = ids[0] if ids else []
            metadatas = metadatas[0] if metadatas else []

        if not documents:
            return []

        min_len = min(len(documents), len(distances), len(ids), len(metadatas))

        if min_len == 0:
            logger.warning("[Retriever] 결과 데이터 길이 불일치 또는 비어 있음")
            return []

        parsed = []
        for i in range(min_len):
            doc = documents[i]
            dist = distances[i]
            id_ = ids[i]
            meta = metadatas[i]

            if dist is None:
                continue

            score = 1 - dist

            parsed.append({
                "id": id_,
                "text": doc,
                "score": round(score, 4),
                "metadata": meta or {}
            })

        if not parsed:
            return []

        parsed.sort(key=lambda x: x["score"], reverse=True)

        filtered = [
            item for item in parsed
            if item["score"] >= self.sim_threshold
        ]

        if not filtered:
            logger.info("[Retriever] threshold 통과 문서 없음")
            return []

        return filtered[:top_k]