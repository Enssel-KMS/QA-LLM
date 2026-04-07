from pathlib import Path
from typing import List, Optional

import chromadb

from qa_llm.rag.schemas import Chunk

BASE_DIR = Path(__file__).resolve().parents[3]
DB_PATH = BASE_DIR / "project_data" / "vector_db" / "chroma"


class VectorStore:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=str(DB_PATH))
        self.collection = self.client.get_or_create_collection(name="qa_documents")

    def add(self, chunks: List[Chunk], embeddings, session_id: Optional[str] = None):
        if not chunks:
            return

        source_path = chunks[0].source_file_path
        if session_id:
            self.collection.delete(where={"source_file_path": source_path, "session_id": session_id})
        else:
            self.collection.delete(where={"source_file_path": source_path})

        documents = [chunk.chunk_text for chunk in chunks]

        metadatas = [
            {
                "source_file_name": chunk.source_file_name,
                "source_file_path": chunk.source_file_path,
                "source_file_type": chunk.source_file_type,
                "file_hash": chunk.file_hash,
                "chunk_index": chunk.chunk_index,
                "page_no": chunk.page_no,
                "sheet_name": chunk.sheet_name,
                "heading": chunk.heading,
                **({"session_id": session_id} if session_id else {}),
            }
            for chunk in chunks
        ]

        ids = [f"{session_id}:{chunk.chunk_id}" if session_id else chunk.chunk_id for chunk in chunks]

        self.collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids,
        )
