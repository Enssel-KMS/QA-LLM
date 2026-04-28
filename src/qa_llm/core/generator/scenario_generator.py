import json
import os
from typing import Any, List

from qa_llm.core.llm.singleton import llm_client
from qa_llm.core.schemas.domain.scenarios import Scenario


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
            num_predict=1024,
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
            num_predict=1024,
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
        elif self._looks_like_scenario(data):
            raw_scenarios = [data]
        else:
            raise ValueError(f"'scenarios' key is missing: {data}")

        if not raw_scenarios:
            print("scenarios is empty")
            return []

        if not isinstance(raw_scenarios, list):
            print("scenarios type is invalid:", raw_scenarios)
            return []

        scenarios: List[Scenario] = []

        for i, item in enumerate(raw_scenarios, start=1):
            if not isinstance(item, dict):
                print("invalid scenario item:", item)
                continue

            scenario = Scenario(
                scenario_id=f"SCN-{requirement_id.split('-')[-1]}-{i:02d}",
                requirement_id=requirement_id,
                title=item.get("title", ""),
                description=item.get("description", ""),
                test_perspective=item.get("test_perspective", ""),
            )

            scenarios.append(scenario)

        return scenarios

    def _looks_like_scenario(self, data: Any) -> bool:
        if not isinstance(data, dict):
            return False

        required_keys = {"title", "description", "test_perspective"}
        return required_keys.issubset(data.keys())

    # --------------------------------------------------
    # JSON 안전 파싱
    # --------------------------------------------------
    def _parse_json_safe(self, text: str) -> Any:
        text = text.replace("```json", "")
        text = text.replace("```", "")
        text = text.strip()

        decoder = json.JSONDecoder()
        idx = 0

        while idx < len(text):
            try:
                obj, end = decoder.raw_decode(text[idx:])

                if isinstance(obj, (dict, list)):
                    return obj

                idx += end

            except json.JSONDecodeError:
                idx += 1

        print("JSON parsing failed")
        return {}
