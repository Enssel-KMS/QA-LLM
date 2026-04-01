from __future__ import annotations

# 임시 메모리 저장
requirement: str = ""


def handle_requirement(message: str) -> str:
    global requirement

    # 이미 입력된 경우 거절
    if requirement:
        return '이미 요구사항이 입력되어 있습니다.'

    # 저장
    requirement = message

    # 메시지 생성
    lines = [
        "요구사항이 추가되었습니다.",
        "",
        "현재 입력된 요구사항",
        "",
        f"{requirement}",
        "",
        "추가할 파일이 있으시면 추가하세요. 없으시면 시나리오 및 테스트케이스 생성 버튼을 눌러주세요.",
    ]

    return "\n".join(lines)

def reset():
    global requirement
    requirement = ""