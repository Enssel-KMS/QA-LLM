import os
import json
import re

from qa_llm.core.llm.singleton import llm_client


class RequirementSummaryGenerator:

    def __init__(self):
        self.client = llm_client
        self.prompt_template = self._load_prompt_template()

    def _load_prompt_template(self) -> str:

        prompt_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "prompts",
            "summary_prompt.txt"
        )

        prompt_path = os.path.abspath(prompt_path)

        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read()
    
    def _extract_json(self, text: str) -> str:
        match = re.search(r"\{.*?\}", text, re.DOTALL)
        if match:
            return match.group()
        return text

    async def generate(
        self,
        requirement: str,
        context: str = "?놁쓬",
        timeout: int = 300,
        num_predict: int | None = None
    ) -> str:

        prompt = (
            self.prompt_template
            .replace("{requirement}", requirement)
            .replace("{context}", context)
        )

        response = await self.client.generate_async(
            prompt,
            timeout=timeout,
            num_predict=num_predict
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
                raise ValueError(f"summary ?꾨뱶 ?놁쓬 ?먮뒗 ?섎せ???뺤떇: {data}")

            return summary.strip()

        except Exception as e:
            print("??JSON ?뚯떛 ?ㅽ뙣:", json_text)
            raise ValueError(f"?붽뎄?ы빆 遺꾩꽍 以?JSON ?뚯떛 ?ㅽ뙣: {e}\nLLM ?묐떟: {json_text[:200]}")

