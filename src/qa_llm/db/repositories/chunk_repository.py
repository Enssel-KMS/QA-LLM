from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.db.models import ChunkORM, DocumentORM
from qa_llm.rag.schemas import Chunk


class ChunkRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_by_session(self, session_id: UUID) -> list[ChunkORM]:
        return (
            self.db.query(ChunkORM)
            .join(
                DocumentORM,
                DocumentORM.document_id == ChunkORM.document_id,
            )
            .filter(
                ChunkORM.session_id == session_id,
                DocumentORM.session_id == session_id,
                DocumentORM.is_deleted.is_(False),
                DocumentORM.ai_enabled.is_(True),
            )
            .order_by(ChunkORM.chunk_index)
            .all()
        )

    
    def upsert_many(self, session_id: UUID, chunks: list[Chunk]) -> list[str]:
        chunk_ids: list[str] = []
        for chunk in chunks:
            row = self.upsert(session_id, chunk)
            chunk_ids.append(str(row.id))
        return chunk_ids

    def delete_by_document_id(self, session_id: UUID, document_id: UUID) -> int:
        deleted = (
            self.db.query(ChunkORM)
            .filter(
                ChunkORM.session_id == session_id,
                ChunkORM.document_id == document_id,
            )
            .delete(synchronize_session=False)
        )
        return deleted

    
    def upsert(self, session_id: UUID, chunk: Chunk) -> ChunkORM:
        chunk_uuid = UUID(chunk.chunk_id)
        if not chunk.document_id:
            raise ValueError("chunk.document_id is required")
        document_uuid = UUID(chunk.document_id)

        row = (
            self.db.query(ChunkORM)
            .filter(
                ChunkORM.session_id == session_id,
                ChunkORM.chunk_id == chunk_uuid,
            )
            .first()
        )

        if row is None:
            row = ChunkORM(
                chunk_id=chunk_uuid,
                session_id=session_id,
                document_id=document_uuid,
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

        row.document_id = document_uuid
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
