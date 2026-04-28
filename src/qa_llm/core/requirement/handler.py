from __future__ import annotations

import os
import re
from uuid import UUID, uuid4

from qa_llm.core.llm.singleton import llm_client
from qa_llm.db.repositories.requirement_repository import RequirementRepository
from qa_llm.db.session import SessionLocal


def is_requirement_delete_command(message: str) -> bool:
    normalized = re.sub(r"\s+", "", message.strip())
    return normalized.startswith("요구사항삭제")


def _load_validation_prompt() -> str:
    prompt_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "prompts",
        "requirement_validation_prompt.txt",
    )
    prompt_path = os.path.abspath(prompt_path)

    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()


REQUIREMENT_VALIDATION_PROMPT = _load_validation_prompt()


def is_testable_requirement(message: str) -> tuple[bool, str]:
    text = (message or "").strip()
    prompt = REQUIREMENT_VALIDATION_PROMPT.replace("{input}", text)

    result = llm_client.generate_json(prompt)
    if not isinstance(result, dict):
        return False, "요구사항 여부를 판단하지 못했습니다."

    is_requirement = result.get("is_requirement")
    if not isinstance(is_requirement, bool):
        return False, "요구사항 판정 결과 형식이 올바르지 않습니다."

    if not is_requirement:
        return False, str(result.get("reason") or "테스트 가능한 요구사항으로 보기 어렵습니다.")

    target = str(result.get("target_system_or_feature") or "").strip()
    expected = str(result.get("expected_behavior") or "").strip()
    trigger = str(result.get("trigger_or_action") or "").strip()
    conditions = result.get("test_conditions") or []

    if not target:
        return False, "테스트 대상 기능 또는 시스템이 명확하지 않습니다."

    if not expected:
        return False, "기대 동작이 명확하지 않습니다."

    if not trigger and not conditions:
        return False, "사용자 동작 또는 테스트 조건이 명확하지 않습니다."

    return True, str(result.get("reason") or "테스트 가능한 요구사항입니다.")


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

        is_valid_requirement, invalid_reason = is_testable_requirement(message)
        if not is_valid_requirement:
            return (
                "입력하신 내용은 테스트케이스를 생성할 수 있는 요구사항으로 보기 어렵습니다. "
                "기능, 사용자 동작, 조건, 기대 결과가 드러나도록 다시 입력해 주세요.\n\n"
                f"판단 사유: {invalid_reason}\n\n"
                "예: 로그인 실패 시 오류 메시지가 표시되어야 한다",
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
