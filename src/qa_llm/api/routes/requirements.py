from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from qa_llm.db.repositories.requirement_repository import RequirementRepository
from qa_llm.db.session import get_db


router = APIRouter(prefix="/requirements", tags=["requirements"])


@router.get("/{requirement_id}")
def get_requirement(requirement_id: str, db: Session = Depends(get_db)) -> dict:
    requirement = RequirementRepository(db).get_by_id(requirement_id)
    if requirement is None:
        raise HTTPException(status_code=404, detail="Requirement not found")

    return {
        "requirement_id": requirement.requirement_id,
        "title": requirement.title,
        "description": requirement.description,
        "version_no": requirement.version_no,
        "created_at": requirement.created_at,
        "updated_at": requirement.updated_at,
    }
