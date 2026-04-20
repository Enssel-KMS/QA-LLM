from __future__ import annotations

import uuid
from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.db.models import ProfileORM


class ProfileRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_all(self) -> list[ProfileORM]:
        return self.db.query(ProfileORM).order_by(ProfileORM.created_at.asc()).all()

    def create(self, name: str) -> ProfileORM:
        profile = ProfileORM(profile_id=uuid.uuid4(), name=name)
        self.db.add(profile)
        return profile

    def update(self, profile_id: UUID, name: str) -> ProfileORM | None:
        row = self.db.get(ProfileORM, profile_id)
        if row is None:
            return None
        row.name = name
        return row

    def delete(self, profile_id: UUID) -> bool:
        row = self.db.get(ProfileORM, profile_id)
        if row is None:
            return False
        self.db.delete(row)
        return True
