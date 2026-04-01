import os
import json
import re

from qa_llm.core.llm.singleton import llm_client


class RequirementSummaryGenerator:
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
            "summary_prompt.txt",
        )

        prompt_path = os.path.abspath(prompt_path)

        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read()

    # --------------------------------------------------
    # 응답에서 JSON 블록 추출
    # --------------------------------------------------
    def _extract_json(self, text: str) -> str:
        match = re.search(r"\{.*?\}", text, re.DOTALL)
        if match:
            return match.group()
        return text

    # --------------------------------------------------
    # 요구사항 요약 생성
    # --------------------------------------------------
    async def generate(
        self,
        requirement: str,
        context: str = "none",
        timeout: int = 300,
        num_predict: int | None = None,
    ) -> str:
        prompt = (
            self.prompt_template.replace("{requirement}", requirement).replace("{context}", context)
        )

        response = await self.client.generate_async(
            prompt,
            timeout=timeout,
            num_predict=num_predict,
        )

        if isinstance(response, dict):
            response = json.dumps(response)
        elif response is None:
            response = ""
        elif not isinstance(response, str):
            response = str(response)

        print("===== SUMMARY LLM RESPONSE =====")
        print(response)
        print("================================")

        json_text = self._extract_json(response)

        try:
            data = json.loads(json_text)

            summary = data.get("summary")
            if not isinstance(summary, str):
                raise ValueError(f"Missing or invalid 'summary' field: {data}")

            return summary.strip()

        except Exception as e:
            print("JSON parsing failed:", json_text)
            raise ValueError(f"Requirement summary JSON parsing failed: {e}\nLLM response: {json_text[:200]}")
