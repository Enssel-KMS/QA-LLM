from __future__ import annotations

import re
import hashlib  
from typing import List

from qa_llm.rag.schemas import Chunk, LoadedDocument


class Chunker:
    def __init__(self, chunk_size: int = 400, overlap: int = 2):  
        self.chunk_size = chunk_size
        self.overlap = overlap

    
    def _split_sentences(self, text: str) -> List[str]:
        sentences = re.split(r'(?<=[.!?。])\s+|\n+', text)  
        return [s.strip() for s in sentences if s.strip()]

    
    def _make_chunk_id(self, file_hash: str, chunk_index: int) -> str:
        raw = f"{file_hash}_{chunk_index}"
        return hashlib.md5(raw.encode()).hexdigest()  

    def split(self, documents: List[LoadedDocument]) -> List[Chunk]:
        chunks: list[Chunk] = []

        for doc in documents:
            chunk_index = 1  

            sentences = self._split_sentences(doc.text)

            current_chunk: list[str] = []
            current_length = 0

            for sentence in sentences:
                
                if current_length + len(sentence) > self.chunk_size and current_chunk:
                    chunk_text = " ".join(current_chunk).strip()

                    chunks.append(
                        Chunk(
                            chunk_id=self._make_chunk_id(doc.file_hash, chunk_index),  
                            source_file_name=doc.source_file_name,
                            source_file_path=doc.source_file_path,
                            source_file_type=doc.source_file_type,
                            file_hash=doc.file_hash,
                            chunk_index=chunk_index,
                            page_no=doc.page_no,
                            sheet_name=doc.sheet_name,
                            heading=doc.heading,
                            chunk_text=chunk_text,
                        )
                    )
                    chunk_index += 1

                    
                    if self.overlap > 0:
                        current_chunk = current_chunk[-self.overlap:] 
                        current_length = sum(len(s) for s in current_chunk)
                    else:
                        current_chunk = []
                        current_length = 0

                current_chunk.append(sentence)
                current_length += len(sentence)

            
            if current_chunk:
                chunk_text = " ".join(current_chunk).strip()

                chunks.append(
                    Chunk(
                        chunk_id=self._make_chunk_id(doc.file_hash, chunk_index),  
                        source_file_name=doc.source_file_name,
                        source_file_path=doc.source_file_path,
                        source_file_type=doc.source_file_type,
                        file_hash=doc.file_hash,
                        chunk_index=chunk_index,
                        page_no=doc.page_no,
                        sheet_name=doc.sheet_name,
                        heading=doc.heading,
                        chunk_text=chunk_text,
                    )
                )

        return chunks
