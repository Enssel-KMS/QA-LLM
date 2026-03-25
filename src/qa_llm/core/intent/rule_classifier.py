from __future__ import annotations


REQUIREMENT_KEYWORDS = [
    "만들어줘",
    "생성해줘",
    "작성해줘",
    "구현해줘",
    "추가해줘",
    "수정해줘",
    "설계해줘",
    "작성해 줘",
    "생성해 줘",
    "구현해 줘",
    "추가해 줘",
    "수정해 줘",
]

DOCUMENT_KEYWORDS = [
    "문서",
    "파일",
    "첨부",
    "첨부파일",
    "명세",
    "명세서",
    "api 명세",
    "api 명세서",
    "요약",
    "정리",
    "설명",
    "분석",
]

QUESTION_KEYWORDS = [
    "무엇",
    "뭐야",
    "왜",
    "어떻게",
    "설명해줘",
    "알려줘",
    "인가요",
    "이유",
]


def _contains_any(text: str, keywords: list[str]) -> bool:
    return any(keyword in text for keyword in keywords)


def classify_intent(message: str) -> str:
    """
    간단한 rule-based intent 분류기

    반환값:
    - requirement
    - document
    - question
    """
    text = (message or "").strip().lower()

    if not text:
        return "question"

    has_requirement = _contains_any(text, REQUIREMENT_KEYWORDS)
    has_document = _contains_any(text, DOCUMENT_KEYWORDS)
    has_question = _contains_any(text, QUESTION_KEYWORDS)

    # 1순위: 생성/작업 요청이면 requirement
    if has_requirement:
        return "requirement"

    # 2순위: 문서/명세 기반 설명 요청이면 document
    if has_document:
        return "document"

    # 3순위: 나머지는 question
    if has_question:
        return "question"

    return "question"