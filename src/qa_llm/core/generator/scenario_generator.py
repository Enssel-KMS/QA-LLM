import json
import os
from typing import List

from qa_llm.core.llm.client import LLMClient
from qa_llm.core.schemas.scenario import Scenario
from qa_llm.core.llm.singleton import llm_client


class ScenarioGenerator:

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
            "scenario_prompt.txt"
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
        num_predict: int | None = None
    ) -> List[Scenario]:

        prompt = (
            self.prompt_template
            .replace("{requirement}", requirement)
            .replace("{context}", "")
        )
        print("🔥 [SCENARIO PROMPT START]")
        print(prompt)
        print("🔥 [SCENARIO PROMPT END]")

        response = self.client.generate(
            prompt,
            timeout=timeout,
            num_predict=1024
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
        num_predict: int | None = None
    ) -> List[Scenario]:

        prompt = (
            self.prompt_template
            .replace("{requirement}", requirement)
            .replace("{context}", context)
        )

        response = self.client.generate(
            prompt,
            timeout=timeout,
            num_predict=1024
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
        requirement_id: str
    ) -> List[Scenario]:

        data = self._parse_json_safe(response)

        if not isinstance(data, dict) or not data:
            raise ValueError(f"❌ Scenario JSON 파싱 실패: {response}")

        # 🔥 [수정 3] scenarios 없으면 에러 (디버깅용)
        if "scenarios" not in data:
            raise ValueError(f"❌ scenarios 키 없음: {data}")

        # 🔥 [수정 3] 안전 접근
        raw_scenarios = data.get("scenarios", [])

        # 🔥 [수정 4] 빈 값 방어
        if not raw_scenarios:
            print("❌ scenarios 비어있음")
            return []

        if not isinstance(raw_scenarios, list):
            print("❌ scenarios 타입 이상:", raw_scenarios)
            return []

        scenarios: List[Scenario] = []

        for i, item in enumerate(raw_scenarios, start=1):

            # 🔥 [수정 5] item 구조 방어
            if not isinstance(item, dict):
                print("❌ 잘못된 scenario item:", item)
                continue

            scenario = Scenario(
                scenario_id=f"SCN-{requirement_id.split('-')[-1]}-{i:02d}",
                requirement_id=requirement_id,

                # 🔥 [수정 6] .get() 사용 (KeyError 방지)
                title=item.get("title", ""),
                description=item.get("description", ""),
                test_perspective=item.get("test_perspective", "")
            )

            scenarios.append(scenario)

        return scenarios

    # --------------------------------------------------
    # JSON 안전 파싱
    # --------------------------------------------------

    def _parse_json_safe(self, text: str) -> dict:

        print("🔥 [PARSE INPUT RAW]")
        print(repr(text))
        print("🔥 [END PARSE INPUT]")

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

        print("❌ JSON 파싱 실패")
        return {}