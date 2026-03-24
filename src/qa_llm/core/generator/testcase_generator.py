import json
import os
from qa_llm.core.llm.singleton import llm_client
from qa_llm.core.schemas.testcase import TestCase
from qa_llm.core.schemas.scenario import Scenario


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
            시나리오 제목: {scenario.title}
            설명: {scenario.description}
            테스트 관점: {scenario.test_perspective}
        """

        prompt = self.prompt_template.format(
            requirement=requirement,
            scenario=scenario_text
        )

        response = self.client.generate(
            prompt,
            timeout=timeout,
            num_predict=num_predict
        )

        # LLM 응답 로그
        print("===== TESTCASE LLM RESPONSE =====")
        print(response)
        print("=================================")

        data = self._parse_json_safe(response)

        # JSON 구조 검증
        if not isinstance(data, dict):
            raise ValueError(
                f"Invalid LLM testcase response: {data}"
            )

        # LLM이 id 생성했을 경우 제거
        data.pop("id", None)

        # steps 안정화
        if "steps" in data:

            if isinstance(data["steps"], str):
                data["steps"] = [data["steps"]]

            elif isinstance(data["steps"], list):

                fixed_steps = []

                for step in data["steps"]:
                    if isinstance(step, dict):
                        fixed_steps.append(list(step.values())[0])
                    else:
                        fixed_steps.append(step)

                data["steps"] = fixed_steps

        # expected_result dict 방지
        if isinstance(data.get("expected_result"), dict):
            data["expected_result"] = json.dumps(
                data["expected_result"],
                ensure_ascii=False
            )

        testcase = TestCase(
            testcase_id=self._generate_testcase_id(scenario),
            requirement_id=scenario.requirement_id,
            scenario_id=scenario.scenario_id,
            **data
        )

        return testcase

    def _generate_testcase_id(self, scenario: Scenario) -> str:

        scenario_suffix = scenario.scenario_id.replace("SCN-", "")

        return f"TC-{scenario_suffix}-01"

    def _parse_json_safe(self, text: str) -> dict:

        text = text.replace("```json", "")
        text = text.replace("```", "")
        text = text.strip()

        decoder = json.JSONDecoder()

        idx = 0

        while idx < len(text):

            try:
                obj, end = decoder.raw_decode(text[idx:])

                # dict JSON만 허용
                if isinstance(obj, dict):
                    return obj

                idx += end

            except json.JSONDecodeError:
                idx += 1

        raise ValueError(
            f"Valid JSON object not found in LLM response: {text}"
        )