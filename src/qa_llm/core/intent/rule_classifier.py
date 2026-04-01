from __future__ import annotations


CHITCHAT_SET = {
    "안녕", "안녕하세요", "하이", "hello",
    "고마워", "감사", "감사합니다",
    "ㅋㅋ", "ㅎㅎ", "ㅇㅇ", "ㄱㄱ"
}


def classify_by_rule(message: str) -> str:
    text = (message or "").strip().lower()

    if not text:
        return "chitchat"

    # 너무 짧은 입력
    if len(text) <= 2:
        return "chitchat"

    # 단순 잡담
    if text in CHITCHAT_SET:
        return "chitchat"

    return "unknown"