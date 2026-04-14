from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from qa_llm.api.deps import ensure_session_exists
from qa_llm.db.repositories.document_repository import DocumentRepository
from qa_llm.db.session import get_db


router = APIRouter(prefix="/documents", tags=["documents"])


class DocumentToggleRequest(BaseModel):
    session_id: UUID
    ai_enabled: bool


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
    db.commit()
    return {
        "session_id": str(session_id),
        "document_id": str(row.document_id),
        "status": "deleted",
    }
