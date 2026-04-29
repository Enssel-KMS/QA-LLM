from __future__ import annotations

import logging

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from qa_llm.api.deps import ensure_session_exists
from qa_llm.db.models import ChunkORM
from qa_llm.db.repositories.document_repository import DocumentRepository
from qa_llm.db.session import get_db
from qa_llm.rag.embedding import Embedder
from qa_llm.rag.schemas import Chunk
from qa_llm.rag.vector_store import VectorStore
from qa_llm.db.repositories.chunk_repository import ChunkRepository


logger = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/documents", tags=["documents"])


class DocumentToggleRequest(BaseModel):
    session_id: UUID
    ai_enabled: bool


def _is_document_deleted(session_id: UUID, document_id: UUID) -> bool:
    from qa_llm.db.session import SessionLocal

    with SessionLocal() as db:
        return DocumentRepository(db).is_deleted(session_id, document_id)


def _cleanup_deleted_document_vectors(session_id: UUID, source_file_path: str) -> None:
    try:
        VectorStore().delete_by_source_file_path(
            source_file_path=source_file_path,
            session_id=str(session_id),
        )
    except Exception as exc:
        logger.warning(
            "삭제된 문서 vector 정리 실패 session_id=%s source_file_path=%s: %s",
            session_id,
            source_file_path,
            exc,
        )


@router.get("")
def list_documents(session_id: UUID, db: Session = Depends(get_db)) -> dict:
    ensure_session_exists(db, session_id)
    rows = DocumentRepository(db).list_by_session(session_id=session_id)
    return {
        "session_id": str(session_id),
        "count": len(rows),
        "documents": [
            {
                "document_id": str(row.document_id),
                "file_name": row.file_name,
                "file_path": row.file_path,
                "file_type": row.file_type,
                "file_hash": row.file_hash,
                "upload_status": row.upload_status,
                "ai_enabled": row.ai_enabled,
                "is_deleted": row.is_deleted,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
            for row in rows
        ],
    }


@router.patch("/{document_id}/ai-enabled")
def update_document_ai_enabled(
    document_id: UUID,
    req: DocumentToggleRequest,
    db: Session = Depends(get_db),
) -> dict:
    ensure_session_exists(db, req.session_id)
    row = DocumentRepository(db).set_ai_enabled(
        session_id=req.session_id,
        document_id=document_id,
        ai_enabled=req.ai_enabled,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found")

    #
    if req.ai_enabled is False:
        try:
            VectorStore().delete_by_source_file_path(
                source_file_path=row.file_path,
                session_id=str(req.session_id),
            )
        except Exception as exc:
            db.rollback()
            raise HTTPException(status_code=500, detail=f"Vector sync failed: {exc}")
    else:


        DocumentRepository(db).update_status(
            session_id=req.session_id,
            document_id=document_id,
            upload_status="processing",
        )
        db.commit()


        chunk_rows = (
            db.query(ChunkORM)
            .filter(
                ChunkORM.session_id == req.session_id,
                ChunkORM.document_id == document_id,
            )
            .order_by(ChunkORM.chunk_index.asc())
            .all()
        )
        if chunk_rows:
            chunks = [
                Chunk(
                    chunk_id=str(c.chunk_id),
                    document_id=str(c.document_id),
                    source_file_name=c.source_file_name,
                    source_file_path=c.source_file_path,
                    source_file_type=c.source_file_type,
                    file_hash=c.file_hash,
                    chunk_index=c.chunk_index,
                    page_no=c.page_no,
                    sheet_name=c.sheet_name,
                    heading=c.heading,
                    chunk_text=c.chunk_text,
                )
                for c in chunk_rows
            ]
            try:
                embedding_results = Embedder().encode(
                    chunks,
                    should_cancel=lambda: _is_document_deleted(req.session_id, document_id),
                )
                vectors = [r["embedding"] for r in embedding_results]

                if _is_document_deleted(req.session_id, document_id):
                    logger.info(
                        "문서 삭제 감지로 재색인 임베딩 취소 session_id=%s document_id=%s",
                        req.session_id,
                        document_id,
                    )
                    _cleanup_deleted_document_vectors(req.session_id, row.file_path)
                    return {
                        "session_id": str(req.session_id),
                        "document_id": str(document_id),
                        "status": "cancelled",
                    }

                VectorStore().add(chunks, vectors, session_id=str(req.session_id))

                if _is_document_deleted(req.session_id, document_id):
                    logger.info(
                        "문서 삭제 감지로 재색인 벡터 저장 후 정리 session_id=%s document_id=%s",
                        req.session_id,
                        document_id,
                    )
                    _cleanup_deleted_document_vectors(req.session_id, row.file_path)
                    return {
                        "session_id": str(req.session_id),
                        "document_id": str(document_id),
                        "status": "cancelled",
                    }
            except Exception as exc:
                if _is_document_deleted(req.session_id, document_id):
                    logger.info(
                        "문서 삭제 감지로 재색인 취소 session_id=%s document_id=%s",
                        req.session_id,
                        document_id,
                    )
                    _cleanup_deleted_document_vectors(req.session_id, row.file_path)
                    return {
                        "session_id": str(req.session_id),
                        "document_id": str(document_id),
                        "status": "cancelled",
                    }
 
 
                row = DocumentRepository(db).set_ai_enabled(
                    session_id=req.session_id,
                    document_id=document_id,
                    ai_enabled=False,
                )
                if row is not None:
                    DocumentRepository(db).update_status(
                        session_id=req.session_id,
                        document_id=document_id,
                        upload_status="failed",
                    )
                    db.commit()
                raise HTTPException(status_code=500, detail=f"Vector reindex failed: {exc}")

        DocumentRepository(db).update_status(
            session_id=req.session_id,
            document_id=document_id,
            upload_status="ready",
        )

    db.commit()
    return {
        "session_id": str(req.session_id),
        "document_id": str(row.document_id),
        "ai_enabled": row.ai_enabled,
    }


@router.delete("/{document_id}")
def delete_document(
    document_id: UUID,
    session_id: UUID,
    db: Session = Depends(get_db),
) -> dict:
    ensure_session_exists(db, session_id)
    row = DocumentRepository(db).soft_delete(
        session_id=session_id,
        document_id=document_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found")
    
    ChunkRepository(db).delete_by_document_id(
        session_id=session_id,
        document_id=document_id,
    )

    # 문서 soft delete와 함께 vector store에서도 삭제
    try:
        VectorStore().delete_by_source_file_path(
            source_file_path=row.file_path,
            session_id=str(session_id),
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Vector sync failed: {exc}")

    db.commit()
    return {
        "session_id": str(session_id),
        "document_id": str(row.document_id),
        "status": "deleted",
    }
