from __future__ import annotations


def handle_requirement(message: str) -> str:
    """
    requirement 입력은 대화 응답이 아니라 데이터 입력으로 처리한다.
    현재는 DB 저장 없이 안내 메시지만 반환한다.
    """
    return "요구사항이 입력되었습니다. 추가 입력사항이 있으면 계속 작성해주세요."