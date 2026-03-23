# 텍스트를 의미 기반 벡터로 변환하는 역할
from typing import List

from sentence_transformers import SentenceTransformer

from qa_llm.rag.schemas import Chunk


class Embedder:

    def __init__(
        self,
        model_name: str = "nlpai-lab/KoE5"
    ):
        # embedding 모델 로드
        self.model = SentenceTransformer(model_name)

    def encode(self, chunks: List[Chunk]):
        

        # E5 / KoE5 계열은 passage prefix 사용
        texts = [f"passage: {chunk.text}" for chunk in chunks]

        # 텍스트를 벡터로 변환
        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True
        )
        

        return embeddings