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
        self.cross_encoder = CrossEncoder(reranker_model_path)

    def build_bm25(self, chunks: List[Dict[str, Any]]) -> BM25Okapi:
        corpus = [c["text"].split() for c in chunks]
        return BM25Okapi(corpus)


    def _search_with_session(self, query: str, session_id: str, top_k: int):
        if not session_id:
            raise ValueError("session_id is required for retrieval")

        query_embedding = self.embedder.embed_query(query)
        if not query_embedding:
            return {}

        results = self.store.collection.query(
            query_embeddings=[query_embedding],  
            n_results=top_k,
            where={"session_id": session_id},
        )

        return results



    def search(self, query: str, session_id: str, top_k: int = 3):

        fetch_k = max(top_k * self.retrieval_k_multiplier, 5)

        raw_results = self._search_with_session(query, session_id, fetch_k)

        documents = raw_results.get("documents") or []
        ids = raw_results.get("ids") or []
        metadatas = raw_results.get("metadatas") or []
        distances = raw_results.get("distances") or []

        if documents and isinstance(documents[0], list):
            documents = documents[0]
            ids = ids[0] if ids else []
            metadatas = metadatas[0] if metadatas else []
            distances = distances[0] if distances else []

        chunks = []


        for i in range(len(documents)):
            doc = documents[i]
            dist = distances[i] if i < len(distances) else None

            if dist is None:
                continue

            if not doc or len(doc.strip()) < 40:
                continue

            score = 1 / (1 + dist)

            chunks.append({
                "id": ids[i],
                "text": doc,
                "metadata": metadatas[i] or {},
                "vector_score": score   
            })


        if not chunks:
            return []

        bm25 = self.build_bm25(chunks)

        results = self._hybrid_search(query, top_k, chunks, bm25)

        return results


    def _hybrid_search(
        self,
        query: str,
        top_k: int,
        chunks: List[Dict[str, Any]],
        bm25: BM25Okapi,
    ) -> List[Dict[str, Any]]:
        fetch_k = max(top_k * self.retrieval_k_multiplier, 5)

        bm25_results = self._bm25_search(query, fetch_k, chunks, bm25)


        vector_results = [
            {
                "id": c["id"],
                "text": c["text"],
                "score": c["vector_score"],
                "metadata": c["metadata"]
            }
            for c in chunks
        ]


        fused = self._rrf(bm25_results, vector_results)

        if not fused:
            return []

        reranked = self._rerank(query, fused)

        return reranked[:top_k]



    def _bm25_search(
        self,
        query: str,
        top_k: int,
        chunks: List[Dict[str, Any]],
        bm25: BM25Okapi,
    ) -> List[Dict[str, Any]]:
        bm25_scores = bm25.get_scores(query.split())

        indexed = sorted(
            enumerate(bm25_scores),
            key=lambda x: -x[1]
        )[:top_k]

        results = []
        for rank, (idx, raw_score) in enumerate(indexed):
            chunk = chunks[idx]
            text = chunk.get("text", "")

            if not text or len(text.strip()) < 40:
                continue

            max_score = max(bm25_scores)
            normalized = (raw_score / max_score) if max_score > 0 else 0.0

            results.append({
                "id": chunk["id"],
                "text": text,
                "score": round(normalized, 4),
                "metadata": chunk.get("metadata", {})
            })

        return results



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
