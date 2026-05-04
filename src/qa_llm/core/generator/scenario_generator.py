import json
import os
from typing import Any, List

from qa_llm.core.llm.singleton import llm_client
from qa_llm.core.schemas.domain.scenarios import Scenario


REQUIRED_SCENARIO_FIELDS = ("title", "description", "test_perspective")
MAX_SCENARIO_COUNT = 12


class ScenarioGenerator:
    def __init__(self):
        self.client = llm_client

        self.base_prompt_template = self._load_prompt_template("scenario_base_prompt.txt")
        self.rag_prompt_template = self._load_prompt_template("scenario_rag_prompt.txt")

    # --------------------------------------------------
    # Prompt Template 로드
    # --------------------------------------------------
    def _load_prompt_template(self, filename: str) -> str:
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
    # Baseline Scenario 생성
    # --------------------------------------------------
    def generate(
        self,
        requirement: str,
        requirement_id: str,
        timeout: int = 120,
        num_predict: int | None = None,
    ) -> List[Scenario]:
        prompt = self.base_prompt_template.replace("{requirement}", requirement)

        response = self.client.generate(
            prompt,
            timeout=timeout,
            num_predict=4096,
        )

        print("===== LLM RAW RESPONSE =====")
        print(response)
        print("============================")

        return self._parse_scenarios(response, requirement_id)

    # --------------------------------------------------
    # RAG 기반 Scenario 생성
    # --------------------------------------------------
    def generate_with_rag(
        self,
        requirement: str,
        requirement_id: str,
        context: str,
        timeout: int = 120,
        num_predict: int | None = None,
    ) -> List[Scenario]:

        prompt = (
            self.rag_prompt_template
            .replace("{requirement}", requirement)
            .replace("{context}", context)
        )

        response = self.client.generate(
            prompt,
            timeout=timeout,
            num_predict=4096,
        )

        print("===== LLM RAW RESPONSE (RAG) =====")
        print(response)
        print("==================================")

        return self._parse_scenarios(response, requirement_id)

    # --------------------------------------------------
    # LLM 응답 파싱
    # --------------------------------------------------
    def _parse_scenarios(
        self,
        response: str,
        requirement_id: str,
    ) -> List[Scenario]:
        data = self._parse_json_safe(response)

        if not data:
            raise ValueError(f"Scenario JSON parse failed: {response}")

        if isinstance(data, list):
            raw_scenarios = data
        elif isinstance(data, dict) and "scenarios" in data:
            raw_scenarios = data.get("scenarios", [])
        elif self._is_valid_scenario_item(data):
            raw_scenarios = [data]
        else:
            raise ValueError(f"'scenarios' key is missing: {data}")

        if not isinstance(raw_scenarios, list):
            raise ValueError(f"'scenarios' must be a list: {raw_scenarios}")

        if not raw_scenarios:
            print("scenarios is empty")
            return []

        scenarios: List[Scenario] = []

        for item in raw_scenarios:
            if not self._is_valid_scenario_item(item):
                print("invalid scenario item:", item)
                continue

            scenario_no = len(scenarios) + 1
            scenario = Scenario(
                scenario_id=f"SCN-{requirement_id.split('-')[-1]}-{scenario_no:02d}",
                requirement_id=requirement_id,
                title=item["title"].strip(),
                description=item["description"].strip(),
                test_perspective=item["test_perspective"].strip(),
            )

            scenarios.append(scenario)

        if len(scenarios) > MAX_SCENARIO_COUNT:
            print(f"scenarios truncated: {len(scenarios)} → {MAX_SCENARIO_COUNT}")
            scenarios = scenarios[:MAX_SCENARIO_COUNT]

        return scenarios

    def _is_valid_scenario_item(self, item: Any) -> bool:
        if not isinstance(item, dict):
            return False

        for field in REQUIRED_SCENARIO_FIELDS:
            value = item.get(field)
            if not isinstance(value, str) or not value.strip():
                return False

        return True

    # --------------------------------------------------
    # JSON 안전 파싱
    # --------------------------------------------------
    def _parse_json_safe(self, text: str) -> Any:
        text = text.replace("```json", "")
        text = text.replace("```", "")
        text = text.strip()

        start_candidates = [idx for idx in (text.find("{"), text.find("[")) if idx != -1]
        if not start_candidates:
            print("JSON parsing failed")
            return {}

        start = min(start_candidates)

        try:
            obj, _ = json.JSONDecoder().raw_decode(text[start:])

            if isinstance(obj, (dict, list)):
                return obj

        except json.JSONDecodeError:
            pass

        print("JSON parsing failed")
        return {}
