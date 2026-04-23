from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.db.models import RequirementORM


class RequirementRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_by_session(self, session_id: UUID) -> list[RequirementORM]:
        return (
            self.db.query(RequirementORM)
            .filter(
                RequirementORM.session_id == session_id,
                RequirementORM.status == "pending",
            )
            .order_by(RequirementORM.created_at.asc())
            .all()
        )

    def delete_by_session(self, session_id: UUID) -> None:
        self.db.query(RequirementORM).filter(
            RequirementORM.session_id == session_id,
            RequirementORM.status == "pending",
        ).delete()


    def get_by_id(self, session_id: UUID, requirement_id: str) -> RequirementORM | None:
        return (
            self.db.query(RequirementORM)
            .filter(
                RequirementORM.session_id == session_id,
                RequirementORM.requirement_id == requirement_id,
            )
            .first()
        )
    
    def complete_by_id(self, session_id: UUID, requirement_id: str) -> None:
        requirement = (
            self.db.query(RequirementORM)
            .filter(
                RequirementORM.session_id == session_id,
                RequirementORM.requirement_id == requirement_id,
            )
            .first()
        )

        if requirement is None:
            return

        requirement.status = "completed"

    def upsert(self, session_id: UUID, requirement_id: str, description: str, title: str | None = None, status: str = "pending") -> RequirementORM:
        requirement = self.db.get(RequirementORM, requirement_id)
        if requirement is None:
            requirement = RequirementORM(
                requirement_id=requirement_id,
                session_id=session_id,
                title=title,
                description=description,
                status=status,
            )
            self.db.add(requirement)
            return requirement

        if requirement.session_id != session_id:
            raise ValueError(f"Requirement '{requirement_id}' belongs to another session")

        requirement.title = title
        requirement.description = description
        return requirement
