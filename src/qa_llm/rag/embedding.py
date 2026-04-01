# 텍스트를 의미 기반 벡터로 변환하는 역할
from typing import List
import requests

from qa_llm.rag.schemas import Chunk


class Embedder:

    def __init__(
        self,
        model_name: str = "nomic-embed-text"  # Ollama embedding 모델
    ):
        self.model_name = model_name
        self.url = "http://localhost:11434/api/embeddings"

    def encode(self, chunks: List[Chunk]):

        embeddings = []

        for chunk in chunks:
            text = f"passage: {chunk.chunk_text}"

            response = requests.post(
                self.url,
                json={
                    "model": self.model_name,
                    "prompt": text
                },
                timeout=60
            )

            result = response.json()

            embeddings.append(result["embedding"])

        return embeddings
