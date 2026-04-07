import logging
import os

from typing import List, Dict, Any

from rank_bm25 import BM25Okapi

from qa_llm.rag.embedding import Embedder
from qa_llm.rag.vector_store import VectorStore
from sentence_transformers import CrossEncoder

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

class Retriever:

    def __init__(
        self,
        store: VectorStore,
        embedder: Embedder,
        sim_threshold: float = 0.7,
        retrieval_k_multiplier: int = 3,
        reranker_model_path: str = None,
    ):
        if reranker_model_path is None:
            reranker_model_path = os.path.join(BASE_DIR, "models", "bge-reranker-v2-m3") 

        self.store = store
        self.embedder = embedder
        self.sim_threshold = sim_threshold
        self.retrieval_k_multiplier = retrieval_k_multiplier
        self.bm25 = None
        self.bm25_chunks: List[Dict[str, Any]] = []
        self.cross_encoder = CrossEncoder(reranker_model_path)

    def build_bm25(self, chunks: List[Dict[str, Any]]):
        self.bm25_chunks = chunks
        corpus = [c["text"].split() for c in chunks]
        self.bm25 = BM25Okapi(corpus)
        logger.info(f"[Retriever] BM25 인덱스 빌드 완료: {len(chunks)}개 청크")

    def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        use_hybrid = self.bm25 is not None and len(self.bm25_chunks) > 0

        if use_hybrid:
            return self._hybrid_search(query, top_k)
        else:
            logger.warning("[Retriever] BM25 미초기화 — Vector 단독 검색으로 fallback")
            return self._vector_search(query, top_k)

    def _hybrid_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        fetch_k = max(top_k * self.retrieval_k_multiplier, 5)

        bm25_results = self._bm25_search(query, fetch_k)
        vector_results = self._vector_search(query, fetch_k)

        fused = self._rrf(bm25_results, vector_results)

        if not fused:
            logger.info("[Retriever] 검색 결과 없음")
            return []
        
        reranked = self._rerank(query, fused)                    

        return reranked[:top_k]
    
    def _rerank(self, query: str, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        pairs = [[query, item["text"]] for item in candidates]
        scores = self.cross_encoder.predict(pairs)

        for item, score in zip(candidates, scores):
            item["rerank_score"] = float(score)

        candidates.sort(key=lambda x: x["rerank_score"], reverse=True)
        return candidates


    def _rrf(
        self,
        bm25_results: List[Dict[str, Any]],
        vector_results: List[Dict[str, Any]],
        k: int = 60
    ) -> List[Dict[str, Any]]:
        scores: Dict[str, float] = {}
        chunks_by_id: Dict[str, Dict[str, Any]] = {}

        for rank, item in enumerate(bm25_results):
            id_ = item["id"]
            scores[id_] = scores.get(id_, 0.0) + 1 / (k + rank + 1)
            chunks_by_id[id_] = item

        for rank, item in enumerate(vector_results):
            id_ = item["id"]
            scores[id_] = scores.get(id_, 0.0) + 1 / (k + rank + 1)
            chunks_by_id[id_] = item

        sorted_ids = sorted(scores, key=lambda x: -scores[x])

        return [
            {**chunks_by_id[id_], "score": round(scores[id_], 4)}
            for id_ in sorted_ids
        ]

    def _bm25_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        bm25_scores = self.bm25.get_scores(query.split())

        indexed = sorted(
            enumerate(bm25_scores),
            key=lambda x: -x[1]
        )[:top_k]

        results = []
        for rank, (idx, raw_score) in enumerate(indexed):
            chunk = self.bm25_chunks[idx]
            text = chunk.get("text", "")

            if not text or len(text.strip()) < 40:
                continue

            max_score = bm25_scores.max() if hasattr(bm25_scores, "max") else max(bm25_scores)
            normalized = (raw_score / max_score) if max_score > 0 else 0.0

            results.append({
                "id": chunk["id"],
                "text": text,
                "score": round(normalized, 4),
                "metadata": chunk.get("metadata", {})
            })

        return results

    def _vector_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        query_embedding = self.embedder.embed_query(query)
        if not query_embedding:
            logger.warning("[Retriever] query embedding 실패")
            return []

        try:
            results = self.store.query(
                query_embedding=query_embedding,
                top_k=top_k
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

        min_len = min(len(documents), len(distances), len(ids), len(metadatas))
        if min_len == 0:
            return []

        parsed = []
        for i in range(min_len):
            doc = documents[i]
            dist = distances[i]

            if dist is None or not doc or len(doc.strip()) < 40:
                continue

            score = 1 / (1 + dist)

            parsed.append({
                "id": ids[i],
                "text": doc,
                "score": round(score, 4),
                "metadata": metadatas[i] or {}
            })

        parsed.sort(key=lambda x: x["score"], reverse=True)

        if self.bm25 is None:
            parsed = [r for r in parsed if r["score"] >= self.sim_threshold]

        return parsed