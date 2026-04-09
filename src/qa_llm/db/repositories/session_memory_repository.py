from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.db.models import SessionMemoryORM


class SessionMemoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, session_id: UUID) -> SessionMemoryORM | None:
        return self.db.get(SessionMemoryORM, session_id)

    def get_summary_text(self, session_id: UUID) -> str:
        row = self.get(session_id)
        return row.summary_text if row is not None else ""

    def upsert(self, session_id: UUID, summary_text: str) -> SessionMemoryORM:
        row = self.db.get(SessionMemoryORM, session_id)
        if row is None:
            row = SessionMemoryORM(
                session_id=session_id,
                summary_text=summary_text,
            )
            self.db.add(row)
            return row

        row.summary_text = summary_text
        row.updated_at = datetime.utcnow()
        return row
