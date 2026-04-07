from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from qa_llm.api.deps import ensure_session_exists
from qa_llm.db.models import RequirementORM
from qa_llm.db.repositories.requirement_repository import RequirementRepository
from qa_llm.db.session import get_db


router = APIRouter(prefix="/requirements", tags=["requirements"])


class RequirementCreateRequest(BaseModel):
    session_id: UUID
    requirement_id: str
    description: str
    title: str | None = None


@router.get("")
def list_requirements(session_id: UUID, db: Session = Depends(get_db)) -> dict:
    ensure_session_exists(db, session_id)
    rows = (
        db.query(RequirementORM)
        .filter(RequirementORM.session_id == session_id)
        .order_by(RequirementORM.created_at.desc())
        .all()
    )
    return {
        "session_id": str(session_id),
        "count": len(rows),
        "requirements": [
            {
                "requirement_id": row.requirement_id,
                "title": row.title,
                "description": row.description,
                "version_no": row.version_no,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
            for row in rows
        ],
    }


@router.get("/{requirement_id}")
def get_requirement(requirement_id: str, session_id: UUID, db: Session = Depends(get_db)) -> dict:
    ensure_session_exists(db, session_id)
    requirement = RequirementRepository(db).get_by_id(session_id=session_id, requirement_id=requirement_id)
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


@router.post("")
def upsert_requirement(req: RequirementCreateRequest, db: Session = Depends(get_db)) -> dict:
    ensure_session_exists(db, req.session_id)
    try:
        row = RequirementRepository(db).upsert(
            session_id=req.session_id,
            requirement_id=req.requirement_id,
            description=req.description,
            title=req.title,
        )
        db.commit()
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))

    return {
        "requirement_id": row.requirement_id,
        "title": row.title,
        "description": row.description,
        "version_no": row.version_no,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }
