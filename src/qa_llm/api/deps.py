from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from qa_llm.db.repositories.session_repository import SessionRepository


def ensure_session_exists(db: Session, session_id: UUID) -> None:
    if not SessionRepository(db).exists(session_id=session_id):
        raise HTTPException(status_code=404, detail="Session not found")
