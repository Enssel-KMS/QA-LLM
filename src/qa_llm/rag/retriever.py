import logging
import os

from typing import List, Dict, Any

from rank_bm25 import BM25Okapi
from typing import List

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



    def _search_with_session(self, query: str, session_id: str, top_k: int):
        if not session_id:
            raise ValueError("session_id is required for retrieval")

        query_embedding = self.embedder.model.encode(
            [f"query: {query}"],
            normalize_embeddings=True
        )

        results = self.store.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
            where={"session_id": session_id},
        )

        return results



    def _search_hybrid(self, query: str, chunks: List[Dict[str, Any]], top_k: int):

        self.build_bm25(chunks)

        use_hybrid = self.bm25 is not None and len(self.bm25_chunks) > 0

        if use_hybrid:
            results = self._hybrid_search(query, top_k)
        else:
            results = self._vector_search(query, top_k)

        return results



    def search(self, query: str, session_id: str, top_k: int = 3):


        raw_results = self._search_with_session(query, session_id, top_k * self.retrieval_k_multiplier)


        documents = raw_results.get("documents") or []
        ids = raw_results.get("ids") or []
        metadatas = raw_results.get("metadatas") or []

        if documents and isinstance(documents[0], list):
            documents = documents[0]
            ids = ids[0] if ids else []
            metadatas = metadatas[0] if metadatas else []

        chunks = []
        for i in range(len(documents)):
            doc = documents[i]
            if not doc or len(doc.strip()) < 40:
                continue

            chunks.append({
                "id": ids[i],
                "text": doc,
                "metadata": metadatas[i] or {}
            })

        if not chunks:
            return []


        results = self._search_hybrid(query, chunks, top_k)

        return results