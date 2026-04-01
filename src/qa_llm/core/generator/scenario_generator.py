import json
import os
from typing import List

from qa_llm.core.llm.client import LLMClient
from qa_llm.core.schemas.domain.scenarios import Scenario
from qa_llm.core.llm.singleton import llm_client


class ScenarioGenerator:

    def __init__(self):
        self.client = llm_client
        self.prompt_template = self._load_prompt_template()

    # --------------------------------------------------
    # Prompt Template 濡쒕뱶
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
    # Baseline Scenario ?앹꽦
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
    # RAG 湲곕컲 Scenario ?앹꽦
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
    # LLM ?묐떟 ?뚯떛
    # --------------------------------------------------

    def _parse_scenarios(
        self,
        response: str,
        requirement_id: str
    ) -> List[Scenario]:

        data = self._parse_json_safe(response)

        if not isinstance(data, dict) or not data:
            raise ValueError(f"??Scenario JSON ?뚯떛 ?ㅽ뙣: {response}")

        
        if "scenarios" not in data:
            raise ValueError(f"??scenarios ???놁쓬: {data}")

        
        raw_scenarios = data.get("scenarios", [])

        
        if not raw_scenarios:
            print("??scenarios 鍮꾩뼱?덉쓬")
            return []

        if not isinstance(raw_scenarios, list):
            print("??scenarios ????댁긽:", raw_scenarios)
            return []

        scenarios: List[Scenario] = []

        for i, item in enumerate(raw_scenarios, start=1):

            
            if not isinstance(item, dict):
                print("???섎せ??scenario item:", item)
                continue

            scenario = Scenario(
                scenario_id=f"SCN-{requirement_id.split('-')[-1]}-{i:02d}",
                requirement_id=requirement_id,

                
                title=item.get("title", ""),
                description=item.get("description", ""),
                test_perspective=item.get("test_perspective", "")
            )

            scenarios.append(scenario)

        return scenarios

    # --------------------------------------------------
    # JSON ?덉쟾 ?뚯떛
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

        print("??JSON ?뚯떛 ?ㅽ뙣")
        return {}
