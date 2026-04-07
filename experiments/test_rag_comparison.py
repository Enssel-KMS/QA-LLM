import sys
import json
from statistics import mean, stdev
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from qa_llm.core.workflow.qa_graph import (
    rag_node,
    scenario_node,
    testcase_node,
)

# ================================
# 실험 설정
# ================================

REQUIREMENT = "사용자 로그인 보안 정책을 검증하기 위한 테스트케이스를 생성하는 기능"
REQUIREMENT_ID = "REQ-001"

FILE_PATH = os.path.join(
    os.path.dirname(__file__),
    "..",
    "uploaded_docs",
    "내부 QA 보안 정책 문서 예시.pdf"
)
FILE_PATH = os.path.abspath(FILE_PATH)

# 변경: 신뢰도 확보
N = 10

BASE_STATE = {
    "requirement": REQUIREMENT,
    "requirement_id": REQUIREMENT_ID,
    "summary": "",
    "retrieved_docs": None,
    "source_chunk_ids": [],
    "scenarios": [],
    "testcases": [],
    "validation_result": False,
    "validation_results": [],
    "retry_count": 0,
}

# ================================
# 평가 기준 (표현 다양성 대응)
# ================================

# 핵심: 키워드 → 패턴 그룹으로 변경
POSITIVE_PATTERNS = {
    "account_based": ["사용자 계정 기준", "계정 기준", "사용자별"],
    "no_increment": ["증가하지", "증가 안", "카운트 유지"],
    "reject_login": ["요청 거부", "처리하지", "로그인 차단"],
    "auto_unlock": ["자동 해제", "시간 후 해제"],
    "admin_unlock": ["관리자", "관리자 해제"],
    "logging": ["로그", "기록", "로그 저장"],
}

NEGATIVE_PATTERNS = {
    "shared_counter": ["모든 사용자 동일", "공통 카운트"],
    "wrong_increment": ["증가한다"],
    "wrong_processing": ["로그인 처리됨"],
    "instant_unlock": ["즉시 해제"],
    "no_logging": ["로그 없음"],
}

WEIGHTS = {
    "account_based": 2,
    "no_increment": 2,
    "reject_login": 2,
    "auto_unlock": 1,
    "admin_unlock": 1,
    "logging": 2,
}

# ================================
# 유틸
# ================================

def extract_text(testcases) -> str:
    texts = []
    for tc in testcases:
        texts.append(tc.title or "")
        texts.append(tc.description or "")
        texts.extend(tc.test_steps or [])
        texts.extend(tc.expected_result or [])
    return " ".join(texts)


def match_patterns(text, patterns):
    return any(p in text for p in patterns)


def score(text: str) -> dict:
    text = text.lower()

    pos_score = 0
    pos_detail = {}

    for key, patterns in POSITIVE_PATTERNS.items():
        hit = match_patterns(text, patterns)
        pos_detail[key] = hit
        if hit:
            pos_score += WEIGHTS[key]

    neg_score = 0
    neg_detail = {}

    for key, patterns in NEGATIVE_PATTERNS.items():
        hit = match_patterns(text, patterns)
        neg_detail[key] = hit
        if hit:
            neg_score += 1

    total_score = pos_score - neg_score
    max_score = sum(WEIGHTS.values())
    ratio = total_score / max_score if max_score > 0 else 0

    return {
        "pos_detail": pos_detail,
        "neg_detail": neg_detail,
        "ratio": round(ratio, 3)
    }


def run_experiment(files):
    state = {**BASE_STATE, "files": files}

    # RAG
    rag_result = rag_node(state)
    state.update(rag_result)

    # 디버깅: RAG 실제 확인
    if state.get("retrieved_docs"):
        print(f"[DEBUG] retrieved_docs: {len(state['retrieved_docs'])}")

    # Scenario
    scenario_result = scenario_node(state)
    state.update(scenario_result)

    # 디버깅: scenario 확인
    if state.get("scenarios"):
        print("[DEBUG] scenario sample:", state["scenarios"][0].title)

    # Testcase
    testcase_result = testcase_node(state)
    state.update(testcase_result)

    text = extract_text(state["testcases"])
    return score(text), state


# ================================
# 실험 실행
# ================================

scores_a = []
scores_b = []

print("\n=== 실험 시작 ===")

for i in range(N):
    print(f"\n--- Run {i+1}/{N} ---")

    # RAG 없음
    score_a, _ = run_experiment([])
    scores_a.append(score_a["ratio"])

    print(f"[RAG 없음] {score_a['ratio']*100:.1f}%")
    print("  +", score_a["pos_detail"])

    # RAG 있음
    score_b, _ = run_experiment([FILE_PATH])
    scores_b.append(score_b["ratio"])

    print(f"[RAG 있음] {score_b['ratio']*100:.1f}%")
    print("  +", score_b["pos_detail"])


# ================================
# 결과 요약
# ================================

avg_a = mean(scores_a)
avg_b = mean(scores_b)

std_a = stdev(scores_a) if len(scores_a) > 1 else 0
std_b = stdev(scores_b) if len(scores_b) > 1 else 0

print("\n" + "="*60)
print("결과 요약")
print("="*60)
print(f"RAG 없음 평균: {avg_a*100:.1f}% (±{std_a:.3f})")
print(f"RAG 있음 평균: {avg_b*100:.1f}% (±{std_b:.3f})")
print(f"향상: +{(avg_b - avg_a)*100:.1f}%")