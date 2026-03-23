from typing import List
from pathlib import Path
import chromadb

from qa_llm.rag.schemas import Chunk

BASE_DIR = Path(__file__).resolve().parents[3]
DB_PATH = BASE_DIR / "project_data" / "vector_db" / "chroma"

class VectorStore:

    def __init__(self):
        # 저장소 연결 및 collection 만들기 
        self.client = chromadb.PersistentClient(
             path=str(DB_PATH)
        )
        self.collection = self.client.get_or_create_collection(
            name="qa_documents"
        )

    def add(self, chunks: List[Chunk], embeddings):
        
        source = chunks[0].source
        self.collection.delete(
            where={"source": source}
        )

        # 텍스트 알맹이만 따로 모은다. 
        documents = [chunk.text for chunk in chunks]

        # 출처 정보 정리: 나중에 어디서 왔는지 알 수 있게 '메타데이터' 생성
        metadatas = [
            {
                "source": chunk.source,
                "page_or_sheet": chunk.page_or_sheet
            }
            for chunk in chunks
        ]

        ids = [
            f"{chunk.source}_{chunk.chunk_id}"
            for chunk in chunks
        ]

        # 최종 저장: ID + 텍스트 + 숫자(임베딩) + 출처를 DB에 넣기
        self.collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        
