from __future__ import annotations


REQUIREMENT_KEYWORDS = [
    "만들어",
    "생성",
    "작성",
    "구현",
    "추가",
    "수정",
    "설계",
    "개발",
    "구성",
    "작성해",
    "생성해",
    "구현해",
    "추가해",
    "수정해",
    "설계해",
    "줘",  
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

    
    if has_question and not has_requirement:
        return "question"

    # 1순위: 생성/작업 요청이면 requirement
    if has_requirement:
        return "requirement"

    # 2순위: 문서/명세 기반 설명 요청이면 document
    if has_document:
        return "document"

    # 3순위: 나머지는 question
    return "question"