from __future__ import annotations

import uuid
from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.db.models import SessionORM


class SessionRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_by_profile(self, profile_id: UUID) -> list[SessionORM]:
        return (
            self.db.query(SessionORM)
            .filter(SessionORM.profile_id == profile_id)
            .order_by(SessionORM.created_at.desc())
            .all()
        )

    def create(self, profile_id: UUID, title: str) -> SessionORM:
        row = SessionORM(session_id=uuid.uuid4(), profile_id=profile_id, title=title)
        self.db.add(row)
        return row

    def exists(self, session_id: UUID) -> bool:
        return self.db.get(SessionORM, session_id) is not None

    def update_title(self, session_id: UUID, title: str) -> SessionORM | None:
        row = self.db.get(SessionORM, session_id)
        if row is None:
            return None
        row.title = title
        return row

    def delete(self, session_id: UUID) -> bool:
        row = self.db.get(SessionORM, session_id)
        if row is None:
            return False
        self.db.delete(row)
        return True
