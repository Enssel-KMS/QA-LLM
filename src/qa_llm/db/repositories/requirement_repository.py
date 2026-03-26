from sqlalchemy.orm import Session

from qa_llm.db.models import RequirementORM


class RequirementRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, requirement_id: str) -> RequirementORM | None:
        return self.db.get(RequirementORM, requirement_id)
