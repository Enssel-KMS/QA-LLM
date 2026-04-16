import json
import os

from qa_llm.core.llm.singleton import llm_client
from qa_llm.core.schemas.domain.testcases import TestCase
from qa_llm.core.schemas.domain.scenarios import Scenario


class TestCaseGenerator:
    def __init__(self):
        self.client = llm_client
        self.prompt_template = self._load_prompt_template()

    # --------------------------------------------------
    # Prompt Template 로드
    # --------------------------------------------------
    def _load_prompt_template(self) -> str:
        prompt_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "prompts",
            "testcase_prompt.txt",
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
        timeout: int = 120,
        num_predict: int | None = None,
    ) -> TestCase:
        # 프롬프트에 시나리오 정보를 주입
        scenario_text = f"""
        시나리오 제목: {scenario.title or ""}
        설명: {scenario.description or ""}
        테스트 관점: {scenario.test_perspective or ""}
        """

        prompt = (
            self.prompt_template.replace("{requirement}", requirement).replace("{scenario}", scenario_text)
        )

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
        data.pop("test_data", None)  # 구 프롬프트 필드 제거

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

        # input_data, expected_status는 api_spec에서 가져오므로 LLM 출력 무시
        data["input_data"] = None
        data["expected_status"] = None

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
