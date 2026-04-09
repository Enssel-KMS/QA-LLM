from __future__ import annotations

# 세션별 요구사항 저장 (session_id -> requirement)
_requirements: dict[str, str] = {}


def handle_requirement(session_id: str, message: str) -> tuple[str, str | None]:
    """요구사항을 처리한다. (답변 텍스트, 저장된 요구사항 or None) 반환"""
    if session_id in _requirements:
        return "이미 요구사항이 입력되어 있습니다.", None

    _requirements[session_id] = message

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
    return _requirements.get(session_id, "")


def reset(session_id: str | None = None) -> None:
    if session_id:
        _requirements.pop(session_id, None)
    else:
        _requirements.clear()