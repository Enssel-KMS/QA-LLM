import json
import os

from qa_llm.core.llm.singleton import llm_client
from qa_llm.core.schemas.domain.testcases import TestCase
from qa_llm.core.schemas.domain.scenarios import Scenario


class TestCaseGenerator:
    def __init__(self):
        self.client = llm_client
        self.base_prompt = self._load_prompt("testcase_prompt.txt")
        self.api_prompt = self._load_prompt("testcase_with_api_prompt.txt")

    # --------------------------------------------------
    # Prompt Template 로드
    # --------------------------------------------------
    def _load_prompt(self, filename: str) -> str:
        prompt_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "prompts",
            filename,
        )

        prompt_path = os.path.abspath(prompt_path)

        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read()

    # --------------------------------------------------
    # 테스트케이스 생성
    # --------------------------------------------------
    def generate(
        self,
        requirement: str,
        scenario: Scenario,
        api_spec: dict | None = None,
        timeout: int = 120,
        num_predict: int | None = None,
        feedback: str | None = None,
    ) -> TestCase:
        # 프롬프트에 시나리오 정보를 주입
        scenario_text = f"""
        시나리오 제목: {scenario.title or ""}
        설명: {scenario.description or ""}
        테스트 관점: {scenario.test_perspective or ""}
        """

        api_spec_context = ""
        if api_spec:
            headers_raw = api_spec.get("headers") or ""
            request_example_raw = api_spec.get("request_example") or ""
            api_spec_context = (
                f"엔드포인트: {api_spec.get('endpoint')}\n"
                f"메서드: {api_spec.get('method')}\n"
                f"헤더: {headers_raw}\n"
                f"요청 예시: {request_example_raw}"
            )
        
        if api_spec:
            prompt_template = self.api_prompt
        else:
            prompt_template = self.base_prompt


        prompt = (
            prompt_template
            .replace("{requirement}", requirement)
            .replace("{scenario}", scenario_text)
            .replace("{api_spec_context}", api_spec_context)
        )

        if feedback:

            correction_block = (
                "[이전 생성에서 발견된 정합성 오류 "
                "- 반드시 수정하십시오]\n"
                f"{feedback}\n"
                "위 오류를 수정하여 "
                "아래 규칙에 따라 다시 생성하십시오.\n\n"
            )

            prompt = correction_block + prompt

        response = self.client.generate(
            prompt,
            timeout=timeout,
            num_predict=num_predict,
        )

        print("===== TESTCASE LLM RESPONSE =====")
        print(response)
        print("=================================")

        data = self._parse_json_safe(response)

        if not isinstance(data, dict):
            print("testcase JSON is not an object:", data)
            return self._empty_testcase(scenario)

        # 누락 필드 기본값 보정
        data.setdefault("title", scenario.title or "")
        data.setdefault("description", scenario.description or "")
        data.setdefault("test_steps", data.pop("steps", []))
        data.setdefault("expected_result", [])

        data.pop("id", None)
        data.pop("test_data", None)   # 구 프롬프트 필드 제거
        data.pop("precondition", None)  # TestCase 스키마에 없는 필드 제거

        # steps 정규화
        if isinstance(data.get("test_steps"), str):
            data["test_steps"] = [data["test_steps"]]
        elif isinstance(data.get("test_steps"), list):
            fixed_steps = []
            for step in data["test_steps"]:
                if isinstance(step, dict):
                    fixed_steps.append(list(step.values())[0])
                else:
                    fixed_steps.append(step)
            data["test_steps"] = fixed_steps

        data["expected_result"] = self._normalize_expected_result(data.get("expected_result"))


        if api_spec:

            if "input_data" not in data:
                print("input_data missing")

            if "expected_status" not in data:
                print("expected_status missing")

            input_data = data.get("input_data")
            expected_status = data.get("expected_status")

            if not isinstance(input_data, dict):
                print("input_data invalid → None")
                input_data = None

            if not isinstance(expected_status, int):
                print("expected_status invalid → None")
                expected_status = None

            data["input_data"] = input_data
            data["expected_status"] = expected_status

        try:
            testcase = TestCase(
                testcase_id=self._generate_testcase_id(scenario),
                scenario_id=scenario.scenario_id,
                **data,
            )
        except Exception as e:
            print("TestCase construction failed:", e)
            return self._empty_testcase(scenario)

        return testcase

    def _generate_testcase_id(self, scenario: Scenario) -> str:
        scenario_suffix = scenario.scenario_id.replace("SCN-", "")
        return f"TC-{scenario_suffix}-01"

    @staticmethod
    def _normalize_expected_result(value) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(v).strip() for v in value if str(v).strip()]
        if isinstance(value, dict):
            text = json.dumps(value, ensure_ascii=False)
            return [text] if text else []

        text = str(value).strip()
        return [text] if text else []

    # --------------------------------------------------
    # 최소 스키마 fallback testcase
    # --------------------------------------------------
    def _empty_testcase(self, scenario: Scenario) -> TestCase:
        return TestCase(
            testcase_id=self._generate_testcase_id(scenario),
            scenario_id=scenario.scenario_id,
            title=scenario.title or "",
            description=scenario.description or "",
            test_steps=[],
            expected_result=[],
        )

    # --------------------------------------------------
    # JSON 안전 파싱
    # --------------------------------------------------
    def _parse_json_safe(self, text: str) -> dict:
        text = text.replace("```json", "")
        text = text.replace("```", "")
        text = text.strip()

        decoder = json.JSONDecoder()
        idx = 0

        while idx < len(text):
            try:
                obj, end = decoder.raw_decode(text[idx:])
                if isinstance(obj, dict):
                    return obj
                idx += end
            except json.JSONDecodeError:
                idx += 1

        print("JSON parsing failed:", text)
        return {}
