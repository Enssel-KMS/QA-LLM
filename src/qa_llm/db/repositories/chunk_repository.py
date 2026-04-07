from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.db.models import ChunkORM
from qa_llm.rag.schemas import Chunk


class ChunkRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert_many(self, session_id: UUID, chunks: list[Chunk]) -> list[str]:
        chunk_ids: list[str] = []
        for chunk in chunks:
            row = self.upsert(session_id, chunk)
            chunk_ids.append(str(row.chunk_id))
        return chunk_ids

    def upsert(self, session_id: UUID, chunk: Chunk) -> ChunkORM:
        chunk_uuid = UUID(chunk.chunk_id)
        row = self.db.get(ChunkORM, chunk_uuid)

        if row is None:
            # DB has unique(source_file_path, chunk_index), so try natural-key lookup first.
            row = (
                self.db.query(ChunkORM)
                .filter(
                    ChunkORM.source_file_path == chunk.source_file_path,
                    ChunkORM.chunk_index == chunk.chunk_index,
                )
                .first()
            )

        if row is None:
            row = ChunkORM(
                chunk_id=chunk_uuid,
                session_id=session_id,
                source_file_name=chunk.source_file_name,
                source_file_path=chunk.source_file_path,
                source_file_type=chunk.source_file_type,
                file_hash=chunk.file_hash,
                chunk_index=chunk.chunk_index,
                page_no=chunk.page_no,
                sheet_name=chunk.sheet_name,
                heading=chunk.heading,
                chunk_text=chunk.chunk_text,
            )
            self.db.add(row)
            return row

        if row.session_id != session_id:
            raise ValueError(
                f"Chunk '{row.chunk_id}' already exists in another session for path '{chunk.source_file_path}'"
            )

        row.source_file_name = chunk.source_file_name
        row.source_file_path = chunk.source_file_path
        row.source_file_type = chunk.source_file_type
        row.file_hash = chunk.file_hash
        row.chunk_index = chunk.chunk_index
        row.page_no = chunk.page_no
        row.sheet_name = chunk.sheet_name
        row.heading = chunk.heading
        row.chunk_text = chunk.chunk_text
        return row
