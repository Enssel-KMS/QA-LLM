from __future__ import annotations

import re
import hashlib
from typing import List
from uuid import uuid4

from qa_llm.rag.schemas import Chunk, LoadedDocument


class Chunker:
    def __init__(self, chunk_size: int = 200, overlap: int = 1):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def _split_paragraphs(self, text: str) -> List[str]:
        return [p.strip() for p in text.split("\n\n") if p.strip()]

    def _split_sentences(self, text: str) -> List[str]:
        lines = text.split("\n")
        sentences = []
        buffer = ""

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if re.match(r"^(\d+\.|-|•)", line):
                if buffer:
                    sentences.append(buffer.strip())
                    buffer = ""
                sentences.append(line)
                continue

            buffer += " " + line

            if re.search(r"[.!?。]$", line):
                sentences.append(buffer.strip())
                buffer = ""

        if buffer:
            sentences.append(buffer.strip())

        return sentences

    def _make_chunk_id(self, file_hash: str | None, chunk_index: int) -> str:
        if file_hash:
            base = file_hash
        else:
            base = str(uuid4())

        raw = f"{base}_{chunk_index}"
        return hashlib.md5(raw.encode()).hexdigest()

    def _flush_chunk(self, current_chunk, doc, chunk_index) -> Chunk:
        chunk_text = " ".join(current_chunk).strip()
        return Chunk(
            chunk_id=self._make_chunk_id(doc.file_hash, chunk_index),
            document_id=None,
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

    def split(self, documents: List[LoadedDocument]) -> List[Chunk]:
        chunks: List[Chunk] = []
        chunk_index = 1

        for doc in documents:
            paragraphs = self._split_paragraphs(doc.text)
            current_chunk: List[str] = []
            current_length = 0

            for paragraph in paragraphs:                          # ← 수정: 루프 안에서 청킹
                sentences = self._split_sentences(paragraph)

                for sentence in sentences:
                    is_list = re.match(r"^(\d+\.|-|•)", sentence)
                    prev_is_list = (
                        current_chunk and
                        re.match(r"^(\d+\.|-|•)", current_chunk[-1])
                    )

                    if (
                        (current_length + len(sentence) > self.chunk_size and current_chunk)
                        or (is_list and current_chunk and not prev_is_list)
                        or (not is_list and prev_is_list and current_chunk)
                    ):
                        chunks.append(self._flush_chunk(current_chunk, doc, chunk_index))
                        chunk_index += 1

                        if self.overlap > 0:
                            current_chunk = current_chunk[-self.overlap:]
                            current_length = sum(len(s) for s in current_chunk)
                        else:
                            current_chunk = []
                            current_length = 0

                    current_chunk.append(sentence)
                    current_length += len(sentence)

            if current_chunk:                                     # ← 마지막 청크 처리
                chunks.append(self._flush_chunk(current_chunk, doc, chunk_index))
                chunk_index += 1

        return chunks
