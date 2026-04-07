from typing import List

from qa_llm.rag.embedding import Embedder
from qa_llm.rag.vector_store import VectorStore


class Retriever:

    def __init__(self, store: VectorStore, embedder: Embedder):

        self.store = store
        self.embedder = embedder

    def search(self, query: str, session_id: str, top_k: int = 3):


        # query embedding (??? vecotr?)
        query_embedding = self.embedder.model.encode(
            [f"query: {query}"],
            normalize_embeddings=True
        )


        # vector search (session ?? ??)
        if not session_id:
            raise ValueError("session_id is required for retrieval")

        results = self.store.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
            where={"session_id": session_id},
        )

        return results
