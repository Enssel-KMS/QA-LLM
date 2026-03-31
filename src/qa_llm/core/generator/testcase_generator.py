import json
import os
from qa_llm.core.llm.singleton import llm_client
from qa_llm.core.schemas.domain.testcases import TestCase
from qa_llm.core.schemas.domain.scenarios import Scenario


class TestCaseGenerator:

    def __init__(self):
        self.client = llm_client
        self.prompt_template = self._load_prompt_template()

    def _load_prompt_template(self) -> str:

        prompt_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "prompts",
            "testcase_prompt.txt"
        )

        prompt_path = os.path.abspath(prompt_path)

        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read()

    def generate(
        self,
        requirement: str,
        scenario: Scenario,
        timeout: int = 120,
        num_predict: int | None = None
    ) -> TestCase:

        
        scenario_text = f"""
        시나리오 제목: {scenario.title or ""}
        설명: {scenario.description or ""}
        테스트 관점: {scenario.test_perspective or ""}
        """

        prompt = (
            self.prompt_template
            .replace("{requirement}", requirement)
            .replace("{scenario}", scenario_text)
        )

        response = self.client.generate(
            prompt,
            timeout=timeout,
            num_predict=num_predict
        )

        print("===== TESTCASE LLM RESPONSE =====")
        print(response)
        print("=================================")

        data = self._parse_json_safe(response)

        
        if not isinstance(data, dict):
            print("❌ testcase JSON 구조 아님:", data)
            return self._empty_testcase(scenario)

        
        data.setdefault("title", scenario.title or "")
        data.setdefault("description", scenario.description or "")
        data.setdefault("test_steps", data.pop("steps", []))
        data.setdefault("expected_result", "")


        data.pop("id", None)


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

        
        if isinstance(data.get("expected_result"), dict):
            data["expected_result"] = json.dumps(
                data["expected_result"],
                ensure_ascii=False
            )

        try:
            testcase = TestCase(
                testcase_id=self._generate_testcase_id(scenario),
                requirement_id=scenario.requirement_id,
                scenario_id=scenario.scenario_id,
                **data
            )
        except Exception as e:
            
            print("❌ TestCase 생성 실패:", e)
            return self._empty_testcase(scenario)

        return testcase

    def _generate_testcase_id(self, scenario: Scenario) -> str:

        scenario_suffix = scenario.scenario_id.replace("SCN-", "")
        return f"TC-{scenario_suffix}-01"

    
    def _empty_testcase(self, scenario: Scenario) -> TestCase:
        return TestCase(
            testcase_id=self._generate_testcase_id(scenario),
            requirement_id=scenario.requirement_id,
            scenario_id=scenario.scenario_id,
            title=scenario.title or "",
            description=scenario.description or "",
            test_steps=[],
            expected_result=""
        )

    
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

        print("❌ JSON 파싱 실패:", text)

        
        return {}