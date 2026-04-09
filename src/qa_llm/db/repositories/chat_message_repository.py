from __future__ import annotations

import uuid
from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.db.models import ChatMessageORM


class ChatMessageRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, session_id: UUID, role: str, content: str) -> ChatMessageORM:
        row = ChatMessageORM(
            message_id=uuid.uuid4(),
            session_id=session_id,
            role=role,
            content=content,
        )
        self.db.add(row)
        return row

    def list_recent(self, session_id: UUID, limit: int = 20) -> list[ChatMessageORM]:
        return (
            self.db.query(ChatMessageORM)
            .filter(ChatMessageORM.session_id == session_id)
            .order_by(ChatMessageORM.created_at.desc())
            .limit(limit)
            .all()
        )
