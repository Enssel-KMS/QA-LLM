from __future__ import annotations

from uuid import UUID, uuid4

from qa_llm.db.models import RequirementORM
from qa_llm.db.repositories.requirement_repository import RequirementRepository
from qa_llm.db.session import SessionLocal


def handle_requirement(session_id: str, message: str) -> tuple[str, str | None]:
    """요구사항을 처리한다. (답변 텍스트, 저장된 요구사항 or None) 반환"""
    sid = UUID(session_id)

    with SessionLocal() as db:
        repo = RequirementRepository(db)
        existing = repo.list_by_session(sid)

        if existing:
            return "이미 요구사항이 입력되어 있습니다.", None

        requirement_id = str(uuid4())
        repo.upsert(session_id=sid, requirement_id=requirement_id, description=message)
        db.commit()

    lines = [
        "요구사항이 추가되었습니다.",
        "",
        "현재 입력된 요구사항",
        "",
        f"{message}",
        "",
        "추가할 파일이 있으시면 추가하세요. 없으시면 시나리오 및 테스트케이스 생성 버튼을 눌러주세요.",
    ]

    return "\n".join(lines), message


def get_requirement(session_id: str) -> str:
    sid = UUID(session_id)
    with SessionLocal() as db:
        rows = RequirementRepository(db).list_by_session(sid)
        return rows[0].description if rows else ""


def reset(session_id: str | None = None) -> None:
    with SessionLocal() as db:
        repo = RequirementRepository(db)
        if session_id:
            repo.delete_by_session(UUID(session_id))
        else:
            db.query(RequirementORM).delete()
        db.commit()
