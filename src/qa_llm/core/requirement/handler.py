from __future__ import annotations

import re
from uuid import UUID, uuid4

from qa_llm.db.repositories.requirement_repository import RequirementRepository
from qa_llm.db.session import SessionLocal


def is_requirement_delete_command(message: str) -> bool:
    normalized = re.sub(r"\s+", "", message.strip())
    return normalized.startswith("요구사항삭제")


def handle_requirement(session_id: str, message: str) -> tuple[str, str | None, str | None, bool]:
    """요구사항을 처리한다. (답변 텍스트, 저장된 요구사항 or None, requirement_id or None, 삭제 여부) 반환"""
    sid = UUID(session_id)

    with SessionLocal() as db:
        repo = RequirementRepository(db)

        pending_requirements = repo.list_by_session(sid)

        if is_requirement_delete_command(message):

            if pending_requirements:
                  repo.delete_by_session(sid)
                  db.commit()
                  return (
                        "요구사항을 삭제했습니다. 새 요구사항을 입력해 주세요.",
                        None,
                        None,
                        True,
                    )
            return (
                "삭제할 요구사항이 없습니다. 새 요구사항을 입력해 주세요.",
                None,
                None,
                True,
            )

        if pending_requirements:
            return (
                "이미 요구사항이 입력되어 있습니다. "
                "시나리오 및 테스트케이스 생성을 진행하시거나, "
                "삭제를 원하시면 '요구사항 삭제'를 입력해주세요.",
                None,
                None,
                False,
            )

        requirement_id = str(uuid4())

        repo.upsert(
            session_id=sid,
            requirement_id=requirement_id,
            description=message,
            status="pending",
        )
        db.commit()

        lines = [
        "요구사항이 추가되었습니다.",
        "",
        "현재 입력된 요구사항",
        "",
        f"{message}",
        "",
        "추가할 파일이 있으시면 추가하세요. 없으시면 시나리오 및 테스트케이스 생성 버튼을 눌러주세요.",
        '입력된 요구사항 삭제를 원하시면 "요구사항 삭제"를 입력해주세요.',
        ]

        return "\n".join(lines), message, requirement_id, False



def get_requirement(session_id: str) -> str:
    sid = UUID(session_id)
    with SessionLocal() as db:
        rows = RequirementRepository(db).list_by_session(sid)
        return rows[0].description if rows else ""


def reset(session_id: str) -> None:
    with SessionLocal() as db:
        repo = RequirementRepository(db)
        repo.delete_by_session(UUID(session_id))
        db.commit()
