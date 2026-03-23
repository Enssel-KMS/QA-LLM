# 긴 텍스트를 작은 텍스트 조각으로 분할
from typing import List

from qa_llm.rag.schemas import LoadedDocument, Chunk


class Chunker:

    def __init__(
        self,
        chunk_size: int = 400, # 텍스트를 최대 몇 글자씩 자를 것인지 정한다.
        overlap: int = 80 # 문맥의 연결고리 유지하기 위해 겹친다. 
    ):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def split(self, documents: List[LoadedDocument]) -> List[Chunk]:
        

        chunks: List[Chunk] = []
        chunk_id = 1

        for doc in documents:

            text = doc.text # 텍스트 가져옴 

            start = 0

            while start < len(text):

                end = start + self.chunk_size # 자를 범위 설정 

                chunk_text = text[start:end].strip()
                

                if chunk_text: # 조각 생성 

                    chunks.append(
                        Chunk(
                            chunk_id=f"chunk_{chunk_id:05d}",
                            source=doc.source,
                            page_or_sheet=doc.page_or_sheet,
                            text=chunk_text
                        )
                    )

                    chunk_id += 1

                start += self.chunk_size - self.overlap # 다음 시작점으로 이동 (0 ~ 400 -> 320 ~ 720...)
                
        return chunks