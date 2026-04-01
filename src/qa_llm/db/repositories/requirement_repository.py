from sqlalchemy.orm import Session

from qa_llm.db.models import RequirementORM


class RequirementRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, requirement_id: str) -> RequirementORM | None:
        return self.db.get(RequirementORM, requirement_id)

    def upsert(self, requirement_id: str, description: str, title: str | None = None) -> RequirementORM:
        requirement = self.db.get(RequirementORM, requirement_id)
        if requirement is None:
            requirement = RequirementORM(
                requirement_id=requirement_id,
                title=title,
                description=description,
            )
            self.db.add(requirement)
            return requirement

        requirement.title = title
        requirement.description = description
        return requirement
