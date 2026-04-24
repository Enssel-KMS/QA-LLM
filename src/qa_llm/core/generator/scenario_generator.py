import json
import os
from typing import List

from qa_llm.core.llm.singleton import llm_client
from qa_llm.core.schemas.domain.scenarios import Scenario


class ScenarioGenerator:
    ALLOWED_PERSPECTIVES = ("Positive", "Negative", "Boundary", "State", "Exception")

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
        return self._generate_with_validation(prompt, requirement_id, timeout, num_predict)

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
        return self._generate_with_validation(prompt, requirement_id, timeout, num_predict)

    # --------------------------------------------------
    # LLM 응답 파싱
    # --------------------------------------------------
    def _parse_scenarios(
        self,
        response: str,
        requirement_id: str,
    ) -> List[Scenario]:
        data = self._parse_json_safe(response)

        if not isinstance(data, dict) or not data:
            raise ValueError(f"Scenario JSON parse failed: {response}")

        if "scenarios" not in data:
            raise ValueError(f"'scenarios' key is missing: {data}")

        raw_scenarios = data.get("scenarios", [])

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

            perspective = self._normalize_perspective(item.get("test_perspective", ""))
            scenario = Scenario(
                scenario_id=f"SCN-{requirement_id.split('-')[-1]}-{i:02d}",
                requirement_id=requirement_id,
                title=item.get("title", ""),
                description=item.get("description", ""),
                test_perspective=perspective,
            )

            scenarios.append(scenario)

        self._validate_scenarios(scenarios)
        return scenarios

    def _generate_with_validation(
        self,
        prompt: str,
        requirement_id: str,
        timeout: int,
        num_predict: int | None,
    ) -> List[Scenario]:
        corrective_guidance = ""
        last_error = ""

        for _ in range(3):
            request_prompt = prompt
            if corrective_guidance:
                request_prompt = (
                    f"{prompt}\n\n[재생성 지시]\n"
                    f"{corrective_guidance}\n"
                    "- 최종 JSON만 출력하십시오."
                )

            response = self.client.generate(
                request_prompt,
                timeout=timeout,
                num_predict=1024 if num_predict is None else num_predict,
            )

            print("===== LLM RAW RESPONSE =====")
            print(response)
            print("============================")

            try:
                return self._parse_scenarios(response, requirement_id)
            except ValueError as exc:
                last_error = str(exc)
                corrective_guidance = (
                    f"이전 출력 오류: {last_error}\n"
                    "- Positive, Negative, Boundary, State, Exception 관점을 각각 1개씩 총 5개 생성하십시오.\n"
                    "- test_perspective는 허용값만 사용하고, title은 서로 중복되지 않게 작성하십시오."
                )

        raise ValueError(last_error or "Scenario validation failed")

    def _normalize_perspective(self, value: str) -> str:
        lowered = (value or "").strip().lower()
        mapping = {
            "positive": "Positive",
            "negative": "Negative",
            "boundary": "Boundary",
            "state": "State",
            "exception": "Exception",
        }
        return mapping.get(lowered, (value or "").strip())

    def _validate_scenarios(self, scenarios: List[Scenario]) -> None:
        if len(scenarios) != 5:
            raise ValueError("Exactly 5 scenarios are required")

        perspectives: list[str] = []
        seen_titles: set[str] = set()

        for scenario in scenarios:
            title = (scenario.title or "").strip()
            if not title:
                raise ValueError("Scenario title must not be empty")
            if title in seen_titles:
                raise ValueError("Scenario titles must be unique")
            seen_titles.add(title)

            description = (scenario.description or "").strip()
            if not description:
                raise ValueError("Scenario description must not be empty")

            perspective = (scenario.test_perspective or "").strip()
            if perspective not in self.ALLOWED_PERSPECTIVES:
                raise ValueError(f"Invalid test_perspective: {perspective}")
            perspectives.append(perspective)

        for required in self.ALLOWED_PERSPECTIVES:
            if perspectives.count(required) != 1:
                raise ValueError(f"Perspective count must be exactly one: {required}")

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

        print("JSON parsing failed")
        return {}
