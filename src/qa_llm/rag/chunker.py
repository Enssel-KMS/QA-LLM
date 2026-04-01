from __future__ import annotations

import uuid
from typing import List

from qa_llm.rag.schemas import Chunk, LoadedDocument


class Chunker:
    def __init__(self, chunk_size: int = 400, overlap: int = 80):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def split(self, documents: List[LoadedDocument]) -> List[Chunk]:
        chunks: list[Chunk] = []
        chunk_index = 1

        for doc in documents:
            text = doc.text
            start = 0

            while start < len(text):
                end = start + self.chunk_size
                chunk_text = text[start:end].strip()

                if chunk_text:
                    chunks.append(
                        Chunk(
                            chunk_id=str(uuid.uuid4()),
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

                start += self.chunk_size - self.overlap

        return chunks
