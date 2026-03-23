from typing import List

from qa_llm.rag.embedding import Embedder
from qa_llm.rag.vector_store import VectorStore


class Retriever:

    def __init__(self, store: VectorStore, embedder: Embedder):

        self.store = store
        self.embedder = embedder

    def search(self, query: str, top_k: int = 3):
        

        # query embedding (쿼리를 vecotr로)
        query_embedding = self.embedder.model.encode(
            [f"query: {query}"],
            normalize_embeddings=True
        )
        

        # vector search (vector db에서 가장 비슷한 vector 찾는다.)
        results = self.store.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k
        )


        return results