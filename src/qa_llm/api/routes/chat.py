from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from qa_llm.api.deps import ensure_session_exists
from qa_llm.core.generator.chat_generator import ChatGenerator
from qa_llm.db.repositories.chat_message_repository import ChatMessageRepository
from qa_llm.db.repositories.session_memory_repository import SessionMemoryRepository
from qa_llm.db.session import get_db


router = APIRouter(tags=["chat"])

chat_generator = ChatGenerator()


class SessionMessageRequest(BaseModel):
    message: str = Field(min_length=1)
    history_limit: int = Field(default=20, ge=1, le=100)


class LegacyChatRequest(BaseModel):
    message: str
    session_id: UUID
    history_limit: int = Field(default=20, ge=1, le=100)


async def _process_chat_message(
    db: Session,
    session_id: UUID,
    message: str,
    history_limit: int,
) -> str:
    ensure_session_exists(db, session_id)

    message_repo = ChatMessageRepository(db)
    memory_repo = SessionMemoryRepository(db)

    message_repo.create(session_id=session_id, role="user", content=message)
    db.commit()

    history_rows = message_repo.list_recent(session_id=session_id, limit=history_limit)
    ordered_rows = list(reversed(history_rows))
    history = [
        {"role": row.role, "content": row.content}
        for row in ordered_rows
    ]

    session_summary = memory_repo.get_summary_text(session_id)

    try:
        answer = await run_in_threadpool(
            chat_generator.generate_with_history,
            message,
            history,
            session_summary,
        )
    except (RuntimeError, ValueError) as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Chat generation failed: {exc}")

    message_repo.create(session_id=session_id, role="assistant", content=answer)
    db.commit()

    return answer


@router.get("/sessions/{session_id}/messages")
def get_session_messages(
    session_id: UUID,
    limit: int = 20,
    db: Session = Depends(get_db),
) -> dict:
    ensure_session_exists(db, session_id)

    safe_limit = max(1, min(limit, 100))
    rows = ChatMessageRepository(db).list_recent(session_id=session_id, limit=safe_limit)
    ordered_rows = list(reversed(rows))

    return {
        "session_id": str(session_id),
        "count": len(ordered_rows),
        "messages": [
            {
                "message_id": str(row.message_id),
                "role": row.role,
                "content": row.content,
                "created_at": row.created_at,
            }
            for row in ordered_rows
        ],
    }


@router.post("/sessions/{session_id}/messages")
async def post_session_message(
    session_id: UUID,
    req: SessionMessageRequest,
    db: Session = Depends(get_db),
) -> dict:
    answer = await _process_chat_message(
        db=db,
        session_id=session_id,
        message=req.message,
        history_limit=req.history_limit,
    )
    return {
        "session_id": str(session_id),
        "answer": answer,
    }


@router.post("/chat")
async def chat_legacy(
    req: LegacyChatRequest,
    db: Session = Depends(get_db),
) -> dict:
    answer = await _process_chat_message(
        db=db,
        session_id=req.session_id,
        message=req.message,
        history_limit=req.history_limit,
    )
    return {
        "answer": answer,
        "session_id": str(req.session_id),
        "requirements": [],
    }
