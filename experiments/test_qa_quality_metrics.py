"""
QA 산출물 품질 지표 실험 v2

4개 품질 평가 차원:
  Executability     (실행 가능성) = (Actionability + Target Clarity + Sequence Validity) / 3
  Input Specificity (입력 구체성) = Rule(exist) + LLM(specificity)
  Testability       (판단 가능성) = 0.6 × Objectivity + 0.4 × Observability
  Alignment         (정합성)      = min(Scenario, Validity, Causal)

최종 점수:
  Alignment < 0.5 → 0.0
  else            → (Executability + Input Specificity + Testability) / 3

품질 기준:
  High   >= 0.85
  Medium  0.70 ~ 0.85
  Low    < 0.70
"""

import sys
import os
import re
import json
import csv
import datetime
from statistics import mean

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from qa_llm.core.generator.scenario_generator import ScenarioGenerator
from qa_llm.core.generator.testcase_generator import TestCaseGenerator
from qa_llm.core.validator.testcase_validator import TestCaseValidator
from qa_llm.core.llm.singleton import llm_client

# ================================
# 5개 요구사항
# ================================

REQUIREMENTS = [
    {
        "id": "REQ-AUTH-001",
        "name": "Auth - 계정 잠금",
        "requirement": "사용자가 로그인 시 잘못된 비밀번호를 연속 3회 입력하면 계정이 잠겨야 한다.",
    },
    {
        "id": "REQ-COM-001",
        "name": "E-commerce - 재고 소진 자동 취소",
        "requirement": "사용자가 상품을 주문한 후 결제 완료 이전에 재고가 소진되면 주문이 자동 취소되어야 한다.",
    },
    {
        "id": "REQ-FILE-001",
        "name": "File Upload - 용량 초과 차단",
        "requirement": "사용자가 허용 용량(10MB)을 초과하는 파일을 업로드하면 업로드가 차단되고 오류 메시지가 표시되어야 한다.",
    },
    {
        "id": "REQ-INT-001",
        "name": "Integration Failure - PG사 응답 지연",
        "requirement": "결제 승인 요청 중 외부 PG사의 응답이 일정 시간 내 도착하지 않으면 결제는 실패로 처리되고 사용자에게 명확한 오류 메시지가 표시되어야 한다.",
    },
    {
        "id": "REQ-LOG-001",
        "name": "Logistics - 배송 추적 + SMS",
        "requirement": "주문 상태가 '배송 중'으로 변경되면 배송 추적 API를 통해 운송장 번호가 자동 생성되고 사용자에게 SMS 알림이 발송되어야 한다.",
    },
]

# ================================
# 공통 유틸
# ================================

SEP      = "=" * 72
SEP_THIN = "-" * 72
QUALITY_THRESHOLDS = {"High": 0.85, "Medium": 0.70}

INPUT_VALUE_PATTERNS = [
    r"'[^']{1,}'",          # 따옴표로 감싼 값
    r'"[^"]{2,}"',          # 큰따옴표로 감싼 값
    r"\d+\s*(MB|KB|GB|mb|kb|gb|ms|초|분)",  # 숫자+단위
    r"\d{3}-\d{3,4}-\d{4}", # 전화번호
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+",   # 이메일
    r"http[s]?://\S+",       # URL
    r"\b\d{3}\b",            # HTTP 상태코드 (3자리 숫자)
    r"true|false",           # 불리언
    r"Bearer\s\S+",          # 토큰
]


def _has_input_value(text: str) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in INPUT_VALUE_PATTERNS)


def _parse_llm_json(response: str, keys: list) -> dict | None:
    match = re.search(r'\{[^{}]*\}', response, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group())
        if all(k in data for k in keys):
            return data
    except (json.JSONDecodeError, ValueError):
        pass
    return None


def _bar(score: float, width: int = 20) -> str:
    filled = round(score * width)
    return "[" + "█" * filled + "░" * (width - filled) + f"] {score:.3f}"


def quality_grade(score: float) -> str:
    if score >= QUALITY_THRESHOLDS["High"]:
        return "High  ★★★"
    if score >= QUALITY_THRESHOLDS["Medium"]:
        return "Medium ★★☆"
    return "Low   ★☆☆"


# ================================
# 1. Executability (실행 가능성) - LLM
# ================================

def score_executability(testcase) -> dict:
    steps_text = "\n".join(
        f"  {i+1}. {s}" for i, s in enumerate(testcase.test_steps or [])
    )

    prompt = f"""당신은 QA 전문가입니다. 아래 테스트케이스의 테스트 단계(steps)를 보고 3가지 항목을 각각 0 / 0.5 / 1.0 중 하나로 평가하세요.

[평가 항목]
1. actionability (행동 동사가 있는가?)
   - 1.0: 모든 step에 클릭·입력·접속·선택 등 실제 수행 가능한 행동 동사가 있음
   - 0.5: 일부 step에 "확인한다"·"테스트한다" 등 모호한 동사 사용
   - 0.0: 대부분의 step에 행동 동사가 없거나 매우 추상적

2. target_clarity (행동의 대상이 명확한가?)
   - 1.0: 어떤 버튼·필드·화면인지 모든 step에서 특정 가능
   - 0.5: 일부 step만 대상이 명확
   - 0.0: 대상이 전혀 명시되지 않음 ("버튼을 클릭한다" 등)

3. sequence_validity (순서대로 실행하면 테스트가 수행되는가?)
   - 1.0: step 순서가 논리적이고 그대로 따라 하면 테스트 완성
   - 0.5: 순서가 대체로 맞으나 일부 단계가 빠지거나 어색함
   - 0.0: 순서가 뒤바뀌거나 빠진 단계로 실행 불가

[테스트케이스]
제목: {testcase.title}

테스트 단계:
{steps_text}

[응답 규칙] JSON만 출력하세요. 다른 텍스트 금지.
{{"actionability": 0.0, "target_clarity": 0.0, "sequence_validity": 0.0}}"""

    try:
        response = llm_client.generate(prompt, timeout=60, num_predict=128)
        data = _parse_llm_json(response, ["actionability", "target_clarity", "sequence_validity"])
        if data:
            action   = max(0.0, min(1.0, float(data["actionability"])))
            target   = max(0.0, min(1.0, float(data["target_clarity"])))
            sequence = max(0.0, min(1.0, float(data["sequence_validity"])))
            return {
                "actionability":     round(action, 3),
                "target_clarity":    round(target, 3),
                "sequence_validity": round(sequence, 3),
                "executability":     round((action + target + sequence) / 3, 3),
            }
    except Exception as e:
        print(f"    [WARN] Executability LLM 평가 실패: {e}")

    return {"actionability": 0.5, "target_clarity": 0.5, "sequence_validity": 0.5, "executability": 0.5}


# ================================
# 2. Input Specificity (입력 구체성) - Rule + LLM
# ================================

def score_input_specificity(testcase) -> dict:
    steps = testcase.test_steps or []
    n_steps = len(steps)

    # Rule-based: 입력값 존재 여부
    if n_steps == 0:
        exist_score = 0.0
    else:
        exist_count = sum(1 for s in steps if _has_input_value(s))
        exist_score = round(exist_count / n_steps, 3)

    # exist_score 낮으면 LLM 생략
    if exist_score < 0.7:
        final = round(exist_score * 0.5, 3)
        return {
            "exist_score":       exist_score,
            "specificity_score": None,
            "input_specificity": final,
        }

    # LLM: 입력값 구체성 평가
    steps_text = "\n".join(
        f"  {i+1}. {s}" for i, s in enumerate(steps)
    )

    prompt = f"""당신은 QA 전문가입니다. 아래 테스트 단계에서 입력값이 포함된 step들을 보고 그 입력값이 얼마나 구체적인지 0~1점으로 평가하세요.

[기준]
- 1.0: 모든 입력값이 구체적 (예: "비밀번호 'wrong123!' 입력", "11MB 파일 업로드")
- 0.5: 일부는 구체적이나 "잘못된 값", "유효하지 않은 값" 같은 추상적 표현도 있음
- 0.0: 입력값이 있어도 모두 추상적이어서 실제로 무엇을 입력해야 하는지 알 수 없음

[테스트 단계]
{steps_text}

[응답 규칙] JSON만 출력하세요. 다른 텍스트 금지.
{{"score": 0.0, "reason": "한 줄 이유"}}"""

    specificity_score = 0.5
    try:
        response = llm_client.generate(prompt, timeout=60, num_predict=128)
        data = _parse_llm_json(response, ["score"])
        if data:
            specificity_score = max(0.0, min(1.0, float(data["score"])))
    except Exception as e:
        print(f"    [WARN] Input Specificity LLM 평가 실패: {e}")

    final = round(0.6 * exist_score + 0.4 * specificity_score, 3)
    return {
        "exist_score":       exist_score,
        "specificity_score": round(specificity_score, 3),
        "input_specificity": final,
    }


# ================================
# 3. Testability (판단 가능성) - LLM
# ================================

def score_testability(testcase) -> dict:
    expected_text = "\n".join(
        f"  - {e}" for e in (testcase.expected_result or [])
    )

    if not testcase.expected_result:
        return {"objectivity": 0.0, "observability": 0.0, "testability": 0.0}

    prompt = f"""당신은 QA 전문가입니다. 아래 테스트케이스의 예상 결과(expected result)를 보고 2가지 항목을 각각 0 / 0.5 / 1.0 중 하나로 평가하세요.

[평가 항목]
1. objectivity (기대 결과가 객관적인가?)
   - 1.0: 숫자·상태값·정확한 텍스트로 판단 가능 (예: "HTTP 401", "계정 잠김 메시지 표시")
   - 0.5: 어느 정도 구체적이나 해석 여지 있음
   - 0.0: "정상 동작", "문제없이 완료" 등 주관적·모호한 표현

2. observability (확인 방법이 명확한가?)
   - 1.0: 화면·응답값·DB 등 어디서 어떻게 확인하는지 명확
   - 0.5: 확인 방법이 일부만 명확하거나 암묵적으로 유추 가능
   - 0.0: 어디서 확인해야 하는지 전혀 알 수 없음

[테스트케이스]
제목: {testcase.title}

예상 결과:
{expected_text}

[응답 규칙] JSON만 출력하세요. 다른 텍스트 금지.
{{"objectivity": 0.0, "observability": 0.0}}"""

    try:
        response = llm_client.generate(prompt, timeout=60, num_predict=128)
        data = _parse_llm_json(response, ["objectivity", "observability"])
        if data:
            obj = max(0.0, min(1.0, float(data["objectivity"])))
            obs = max(0.0, min(1.0, float(data["observability"])))
            if obj < 0.5:
                testability = 0.0
            else:
                testability = round(0.6 * obj + 0.4 * obs, 3)
            return {
                "objectivity":   round(obj, 3),
                "observability": round(obs, 3),
                "testability":   testability,
            }
    except Exception as e:
        print(f"    [WARN] Testability LLM 평가 실패: {e}")

    return {"objectivity": 0.5, "observability": 0.5, "testability": 0.5}


# ================================
# 4. Alignment (정합성) - LLM
# ================================

def score_alignment(testcase) -> dict:
    steps_text = "\n".join(
        f"  {i+1}. {s}" for i, s in enumerate(testcase.test_steps or [])
    )
    expected_text = "\n".join(
        f"  - {e}" for e in (testcase.expected_result or [])
    )

    prompt = f"""당신은 QA 전문가입니다. 아래 테스트케이스의 테스트 단계(steps)와 예상 결과(expected result)의 논리적 연결을 3가지 항목으로 각각 0 / 0.5 / 1.0 중 하나로 평가하세요.

[평가 항목]
1. scenario_consistency (Step이 만드는 상황과 expected result가 일치하는가?)
   - 1.0: step이 만드는 상황(예: 계정 잠김)과 expected result가 완전히 일치
   - 0.5: 부분적으로 일치하거나 연관성이 있음
   - 0.0: step의 상황과 expected result가 완전히 다름

2. result_validity (expected result가 그 상황에서 나올 수 있는가?)
   - 1.0: 해당 상황에서 자연스럽게 나올 수 있는 결과
   - 0.5: 가능하지만 불확실하거나 조건부
   - 0.0: 해당 상황에서 절대 나올 수 없는 결과

3. causal_link (마지막 step 행동이 expected result를 직접 만드는가?)
   - 1.0: 마지막 행동이 직접 expected result를 만듦
   - 0.5: 간접적으로 연결되거나 중간 단계가 필요
   - 0.0: 마지막 행동과 expected result가 무관

[테스트케이스]
제목: {testcase.title}

테스트 단계:
{steps_text}

예상 결과:
{expected_text}

[응답 규칙] JSON만 출력하세요. 다른 텍스트 금지.
{{"scenario_consistency": 0.0, "result_validity": 0.0, "causal_link": 0.0}}"""

    try:
        response = llm_client.generate(prompt, timeout=60, num_predict=128)
        data = _parse_llm_json(response, ["scenario_consistency", "result_validity", "causal_link"])
        if data:
            scenario = max(0.0, min(1.0, float(data["scenario_consistency"])))
            validity = max(0.0, min(1.0, float(data["result_validity"])))
            causal   = max(0.0, min(1.0, float(data["causal_link"])))
            alignment = round(min(scenario, validity, causal), 3)
            return {
                "scenario_consistency": round(scenario, 3),
                "result_validity":      round(validity, 3),
                "causal_link":          round(causal, 3),
                "alignment":            alignment,
            }
    except Exception as e:
        print(f"    [WARN] Alignment LLM 평가 실패: {e}")

    return {"scenario_consistency": 0.5, "result_validity": 0.5, "causal_link": 0.5, "alignment": 0.5}


# ================================
# 전체 테스트케이스 평가
# ================================

def evaluate_testcase(tc) -> dict:
    exec_r  = score_executability(tc)
    input_r = score_input_specificity(tc)
    test_r  = score_testability(tc)
    align_r = score_alignment(tc)

    alignment = align_r["alignment"]
    if alignment < 0.5:
        final_score = 0.0
    else:
        final_score = round(
            (exec_r["executability"] + input_r["input_specificity"] + test_r["testability"]) / 3,
            3,
        )

    return {
        "testcase_id":          tc.testcase_id,
        "title":                tc.title,
        "steps":                list(tc.test_steps or []),
        "expected":             list(tc.expected_result or []),
        # Executability
        "actionability":        exec_r["actionability"],
        "target_clarity":       exec_r["target_clarity"],
        "sequence_validity":    exec_r["sequence_validity"],
        "executability":        exec_r["executability"],
        # Input Specificity
        "exist_score":          input_r["exist_score"],
        "specificity_score":    input_r["specificity_score"],
        "input_specificity":    input_r["input_specificity"],
        # Testability
        "objectivity":          test_r["objectivity"],
        "observability":        test_r["observability"],
        "testability":          test_r["testability"],
        # Alignment
        "scenario_consistency": align_r["scenario_consistency"],
        "result_validity":      align_r["result_validity"],
        "causal_link":          align_r["causal_link"],
        "alignment":            alignment,
        # Final
        "final_score":          final_score,
        "grade":                quality_grade(final_score),
    }


# ================================
# 생성 파이프라인
# ================================

scenario_generator = ScenarioGenerator()
testcase_generator = TestCaseGenerator()
validator = TestCaseValidator()

MAX_RETRIES = 2


def _build_alignment_feedback(alignment_issues: list) -> str:
    lines = []
    for issue in alignment_issues:
        llm_fb = issue.get("llm_feedback", "")
        if llm_fb:
            lines.append(llm_fb)
        elif issue.get("message"):
            lines.append(f"- {issue['message']}")
    return "\n".join(lines)


def generate_testcases(req: dict) -> list[dict]:
    scenarios = scenario_generator.generate(req["requirement"], req["id"])
    if not scenarios:
        return []

    results = []
    for scenario in scenarios:
        feedback = None
        testcase = None
        validation = {}
        attempts = 0

        for attempt in range(MAX_RETRIES + 1):
            attempts = attempt + 1
            testcase = testcase_generator.generate(
                req["requirement"], scenario, feedback=feedback
            )
            validation = validator.validate(testcase, scenario=scenario)

            if validation.get("valid"):
                break

            if validation.get("alignment_issues"):
                feedback = _build_alignment_feedback(validation["alignment_issues"])

        results.append({
            "testcase": testcase,
            "attempts": attempts,
            "validator_alignment_valid": validation.get("alignment_valid", True),
            "validator_alignment_issues": validation.get("alignment_issues", []),
        })

    return results


# ================================
# 출력 유틸
# ================================

def print_tc_result(r: dict) -> None:
    print(f"  ┌─ TC: {r['title']}")
    print(f"  │")
    print(f"  │  [Executability]        {_bar(r['executability'])}")
    print(f"  │    Actionability        {_bar(r['actionability'])}")
    print(f"  │    Target Clarity       {_bar(r['target_clarity'])}")
    print(f"  │    Sequence Validity    {_bar(r['sequence_validity'])}")
    print(f"  │")
    print(f"  │  [Input Specificity]    {_bar(r['input_specificity'])}")
    print(f"  │    Exist Score (Rule)   {_bar(r['exist_score'])}")
    spec = r['specificity_score']
    spec_str = _bar(spec) if spec is not None else "[ (exist<0.7, LLM 생략) ]"
    print(f"  │    Specificity (LLM)    {spec_str}")
    print(f"  │")
    print(f"  │  [Testability]          {_bar(r['testability'])}")
    print(f"  │    Objectivity          {_bar(r['objectivity'])}")
    print(f"  │    Observability        {_bar(r['observability'])}")
    print(f"  │")
    print(f"  │  [Alignment]            {_bar(r['alignment'])}")
    print(f"  │    Scenario Consistency {_bar(r['scenario_consistency'])}")
    print(f"  │    Result Validity      {_bar(r['result_validity'])}")
    print(f"  │    Causal Link          {_bar(r['causal_link'])}")
    if r["alignment"] < 0.5:
        print(f"  │    ⚠ Alignment < 0.5 → Final Score 0점 처리")
    print(f"  │")
    va_label = "PASS" if r.get("validator_alignment_valid", True) else "FAIL"
    print(f"  │  [Validator Alignment]  {va_label}")
    attempts = r.get("attempts", 1)
    if attempts > 1:
        print(f"  │  [재생성 횟수]          {attempts - 1}회 (총 {attempts}회 시도)")
    print(f"  │")
    print(f"  └─ Final Score            {_bar(r['final_score'])}  → {r['grade']}")


# ================================
# MAIN
# ================================

all_results = []
_timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
_out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(_out_dir, exist_ok=True)

print(SEP)
print("  QA 산출물 품질 지표 실험 v2")
print("  Executability + Input Specificity + Testability → Final (Alignment 게이트)")
print("  High ≥ 0.85  |  Medium 0.70~0.85  |  Low < 0.70")
print(SEP)

for req in REQUIREMENTS:
    print(f"\n[{req['id']}] {req['name']}")
    print(f"  요구사항: {req['requirement']}")
    print(SEP_THIN)

    try:
        testcases = generate_testcases(req)
    except Exception as e:
        print(f"  ERROR 생성 실패: {e}")
        continue

    if not testcases:
        print("  WARNING 테스트케이스 생성 없음")
        continue

    print(f"  생성된 테스트케이스: {len(testcases)}개\n")

    req_results = []
    for item in testcases:
        tc = item["testcase"]
        r = evaluate_testcase(tc)
        r["attempts"] = item["attempts"]
        r["validator_alignment_valid"] = item["validator_alignment_valid"]
        req_results.append(r)
        print_tc_result(r)
        print()

    if req_results:
        avg_exec  = mean(r["executability"]    for r in req_results)
        avg_inp   = mean(r["input_specificity"] for r in req_results)
        avg_test  = mean(r["testability"]       for r in req_results)
        avg_align = mean(r["alignment"]         for r in req_results)
        avg_final = mean(r["final_score"]       for r in req_results)
        print(f"  ── 요구사항 평균 ──────────────────────────────────────────")
        print(f"  Exec={avg_exec:.3f}  Input={avg_inp:.3f}  Test={avg_test:.3f}  Align={avg_align:.3f}")
        print(f"  Final Score = {avg_final:.3f}  → {quality_grade(avg_final)}")
        print(f"  ────────────────────────────────────────────────────────────")

    all_results.extend(req_results)


# ================================
# 전체 요약
# ================================

print(f"\n{SEP}")
print("  전체 결과 요약")
print(SEP)

if all_results:
    n = len(all_results)

    avg_exec   = mean(r["executability"]        for r in all_results)
    avg_action = mean(r["actionability"]        for r in all_results)
    avg_target = mean(r["target_clarity"]       for r in all_results)
    avg_seq    = mean(r["sequence_validity"]    for r in all_results)

    avg_inp    = mean(r["input_specificity"]    for r in all_results)
    avg_exist  = mean(r["exist_score"]          for r in all_results)
    avg_spec   = mean(r["specificity_score"] for r in all_results
                      if r["specificity_score"] is not None) if any(
                      r["specificity_score"] is not None for r in all_results) else 0.0

    avg_test   = mean(r["testability"]          for r in all_results)
    avg_obj    = mean(r["objectivity"]          for r in all_results)
    avg_obs    = mean(r["observability"]        for r in all_results)

    avg_align  = mean(r["alignment"]            for r in all_results)
    avg_scen   = mean(r["scenario_consistency"] for r in all_results)
    avg_valid  = mean(r["result_validity"]      for r in all_results)
    avg_causal = mean(r["causal_link"]          for r in all_results)

    avg_final  = mean(r["final_score"]          for r in all_results)

    high   = sum(1 for r in all_results if r["final_score"] >= QUALITY_THRESHOLDS["High"])
    medium = sum(1 for r in all_results if QUALITY_THRESHOLDS["Medium"] <= r["final_score"] < QUALITY_THRESHOLDS["High"])
    low    = sum(1 for r in all_results if r["final_score"] < QUALITY_THRESHOLDS["Medium"])
    gated  = sum(1 for r in all_results if r["alignment"] < 0.5)
    va_fail = sum(1 for r in all_results if not r.get("validator_alignment_valid", True))
    retried = sum(1 for r in all_results if r.get("attempts", 1) > 1)

    print(f"  총 테스트케이스       : {n}개")
    print(f"  등급 분포             : High {high}개 / Medium {medium}개 / Low {low}개")
    print(f"  Alignment 게이트 탈락 : {gated}개 (LLM 평가 alignment < 0.5 → 0점)")
    print(f"  Validator Align 실패  : {va_fail}개 (재생성 후 최종 실패)")
    print(f"  재생성 발생           : {retried}개 (alignment 오류로 1회 이상 재시도)")
    print()

    print(f"  ┌─────────────────────────────────────────────────────────┐")
    print(f"  │  Final Score  {_bar(avg_final, 22)}           │")
    print(f"  │  Grade        {quality_grade(avg_final):<46}│")
    print(f"  │                                                         │")
    print(f"  │  = (Executability + Input Specificity + Testability) / 3│")
    print(f"  │    단, Alignment < 0.5 이면 0점                          │")
    print(f"  └─────────────────────────────────────────────────────────┘")
    print()

    print(f"  [Executability]          {_bar(avg_exec)}")
    print(f"    Actionability          {_bar(avg_action)}")
    print(f"    Target Clarity         {_bar(avg_target)}")
    print(f"    Sequence Validity      {_bar(avg_seq)}")
    print()

    print(f"  [Input Specificity]      {_bar(avg_inp)}")
    print(f"    Exist Score (Rule)     {_bar(avg_exist)}")
    print(f"    Specificity (LLM)      {_bar(avg_spec)}")
    print()

    print(f"  [Testability]            {_bar(avg_test)}")
    print(f"    Objectivity            {_bar(avg_obj)}")
    print(f"    Observability          {_bar(avg_obs)}")
    print()

    print(f"  [Alignment]              {_bar(avg_align)}  ← 게이트 조건 (< 0.5 → 0점)")
    print(f"    Scenario Consistency   {_bar(avg_scen)}")
    print(f"    Result Validity        {_bar(avg_valid)}")
    print(f"    Causal Link            {_bar(avg_causal)}")
    print()

    print(f"  ── 품질 기준 ──────────────────────────────────────────────")
    print(f"  High Quality   ★★★  >= 0.85")
    print(f"  Medium Quality ★★☆   0.70 ~ 0.85")
    print(f"  Low Quality    ★☆☆  < 0.70")

print(SEP)


# ================================
# Best vs Worst TC 직접 비교
# ================================

def _print_tc_detail(label: str, r: dict) -> None:
    print(f"  [{label}]  {r['title']}")
    print(f"  ID: {r['testcase_id']}   Grade: {r['grade']}")
    print(f"  Final {r['final_score']:.3f}  │  Exec {r['executability']:.3f}  │  Input {r['input_specificity']:.3f}  │  Test {r['testability']:.3f}  │  Align {r['alignment']:.3f}")
    print()
    print("  ▶ 테스트 단계")
    if r["steps"]:
        for i, s in enumerate(r["steps"], 1):
            print(f"    {i:>2}. {s}")
    else:
        print("    (없음)")
    print()
    print("  ▶ 예상 결과")
    if r["expected"]:
        for e in r["expected"]:
            print(f"    - {e}")
    else:
        print("    (없음)")
    print()
    print("  ▶ 세부 점수")
    print(f"    Executability          {_bar(r['executability'])}")
    print(f"      Actionability        {_bar(r['actionability'])}")
    print(f"      Target Clarity       {_bar(r['target_clarity'])}")
    print(f"      Sequence Validity    {_bar(r['sequence_validity'])}")
    print(f"    Input Specificity      {_bar(r['input_specificity'])}")
    print(f"      Exist Score (Rule)   {_bar(r['exist_score'])}")
    spec = r['specificity_score']
    spec_str = _bar(spec) if spec is not None else "N/A (exist<0.7)"
    print(f"      Specificity (LLM)    {spec_str}")
    print(f"    Testability            {_bar(r['testability'])}")
    print(f"      Objectivity          {_bar(r['objectivity'])}")
    print(f"      Observability        {_bar(r['observability'])}")
    print(f"    Alignment              {_bar(r['alignment'])}")
    print(f"      Scenario Consistency {_bar(r['scenario_consistency'])}")
    print(f"      Result Validity      {_bar(r['result_validity'])}")
    print(f"      Causal Link          {_bar(r['causal_link'])}")
    if r["alignment"] < 0.5:
        print(f"      ⚠ Alignment < 0.5 → Final Score 0점 처리")


if all_results:
    best  = max(all_results, key=lambda r: r["final_score"])
    worst = min(all_results, key=lambda r: r["final_score"])

    print(f"\n{SEP}")
    print("  Best vs Worst TC 직접 비교")
    print(SEP)

    _print_tc_detail("BEST  ★★★", best)
    print(SEP_THIN)
    _print_tc_detail("WORST ★☆☆", worst)

    print()
    print("  ── 점수 차이 ──────────────────────────────────────────────")
    print(f"  Final Score       : {worst['final_score']:.3f} → {best['final_score']:.3f}  (Δ {best['final_score'] - worst['final_score']:+.3f})")
    print(f"  Executability     : {worst['executability']:.3f} → {best['executability']:.3f}  (Δ {best['executability'] - worst['executability']:+.3f})")
    print(f"  Input Specificity : {worst['input_specificity']:.3f} → {best['input_specificity']:.3f}  (Δ {best['input_specificity'] - worst['input_specificity']:+.3f})")
    print(f"  Testability       : {worst['testability']:.3f} → {best['testability']:.3f}  (Δ {best['testability'] - worst['testability']:+.3f})")
    print(f"  Alignment         : {worst['alignment']:.3f} → {best['alignment']:.3f}  (Δ {best['alignment'] - worst['alignment']:+.3f})")

print(SEP)


# ================================
# 결과 저장
# ================================

if all_results:
    summary = {
        "n_testcases":     len(all_results),
        "avg_final":       round(mean(r["final_score"]       for r in all_results), 3),
        "avg_exec":        round(mean(r["executability"]     for r in all_results), 3),
        "avg_input":       round(mean(r["input_specificity"] for r in all_results), 3),
        "avg_test":        round(mean(r["testability"]       for r in all_results), 3),
        "avg_align":       round(mean(r["alignment"]         for r in all_results), 3),
        "grade_high":      sum(1 for r in all_results if r["final_score"] >= QUALITY_THRESHOLDS["High"]),
        "grade_medium":    sum(1 for r in all_results if QUALITY_THRESHOLDS["Medium"] <= r["final_score"] < QUALITY_THRESHOLDS["High"]),
        "grade_low":       sum(1 for r in all_results if r["final_score"] < QUALITY_THRESHOLDS["Medium"]),
        "alignment_gated": sum(1 for r in all_results if r["alignment"] < 0.5),
    }

    experiment = {
        "timestamp":    _timestamp,
        "requirements": [{"id": r["id"], "name": r["name"]} for r in REQUIREMENTS],
        "summary":      summary,
        "results":      all_results,
    }

    json_path = os.path.join(_out_dir, f"run_{_timestamp}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(experiment, f, ensure_ascii=False, indent=2)

    csv_path = os.path.join(_out_dir, f"run_{_timestamp}.csv")
    flat_keys = [k for k in all_results[0].keys() if k not in ("steps", "expected")]
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=flat_keys)
        writer.writeheader()
        for row in all_results:
            writer.writerow({k: row[k] for k in flat_keys})

    print(f"\n  결과 저장 완료")
    print(f"    JSON : {json_path}")
    print(f"    CSV  : {csv_path}")
    print(SEP)
