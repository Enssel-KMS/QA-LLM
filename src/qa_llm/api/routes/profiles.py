from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from qa_llm.db.repositories.profile_repository import ProfileRepository
from qa_llm.db.repositories.session_repository import SessionRepository
from qa_llm.db.session import get_db


router = APIRouter(tags=["profiles", "sessions"])


class ProfileCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    color: str | None = Field(default=None, max_length=20)


class ProfileUpdateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    color: str | None = Field(default=None, max_length=20)


class SessionCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)


class SessionUpdateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)


@router.get("/profiles")
def list_profiles(db: Session = Depends(get_db)) -> dict:
    rows = ProfileRepository(db).list_all()
    return {
        "count": len(rows),
        "profiles": [
            {
                "profile_id": str(row.profile_id),
                "name": row.name,
                "color": row.color,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
            for row in rows
        ],
    }


@router.post("/profiles")
def create_profile(req: ProfileCreateRequest, db: Session = Depends(get_db)) -> dict:
    repo = ProfileRepository(db)
    try:
        row = repo.create(name=req.name.strip(), color=req.color)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Profile name already exists")

    return {
        "profile_id": str(row.profile_id),
        "name": row.name,
        "color": row.color,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }


@router.patch("/profiles/{profile_id}")
def update_profile(profile_id: UUID, req: ProfileUpdateRequest, db: Session = Depends(get_db)) -> dict:
    repo = ProfileRepository(db)
    try:
        row = repo.update(profile_id=profile_id, name=req.name.strip(), color=req.color)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Profile name already exists")
    if row is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    db.commit()
    return {
        "profile_id": str(row.profile_id),
        "name": row.name,
        "color": row.color,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }


@router.delete("/profiles/{profile_id}")
def delete_profile(profile_id: UUID, db: Session = Depends(get_db)) -> dict:
    deleted = ProfileRepository(db).delete(profile_id=profile_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Profile not found")
    db.commit()
    return {"deleted": True, "profile_id": str(profile_id)}


@router.get("/profiles/{profile_id}/sessions")
def list_sessions(profile_id: UUID, db: Session = Depends(get_db)) -> dict:
    rows = SessionRepository(db).list_by_profile(profile_id=profile_id)
    return {
        "profile_id": str(profile_id),
        "count": len(rows),
        "sessions": [
            {
                "session_id": str(row.session_id),
                "profile_id": str(row.profile_id),
                "title": row.title,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
            for row in rows
        ],
    }


@router.post("/profiles/{profile_id}/sessions")
def create_session(profile_id: UUID, req: SessionCreateRequest, db: Session = Depends(get_db)) -> dict:
    row = SessionRepository(db).create(profile_id=profile_id, title=req.title.strip())
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=404, detail="Profile not found")

    return {
        "session_id": str(row.session_id),
        "profile_id": str(row.profile_id),
        "title": row.title,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }


@router.patch("/sessions/{session_id}")
def update_session_title(session_id: UUID, req: SessionUpdateRequest, db: Session = Depends(get_db)) -> dict:
    row = SessionRepository(db).update_title(session_id=session_id, title=req.title.strip())
    if row is None:
        raise HTTPException(status_code=404, detail="Session not found")
    db.commit()
    return {
        "session_id": str(row.session_id),
        "title": row.title,
    }


@router.delete("/sessions/{session_id}")
def delete_session(session_id: UUID, db: Session = Depends(get_db)) -> dict:
    deleted = SessionRepository(db).delete(session_id=session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
    db.commit()
    return {"deleted": True, "session_id": str(session_id)}
