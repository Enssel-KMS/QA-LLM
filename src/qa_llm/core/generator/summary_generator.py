import os

from qa_llm.core.llm.client import LLMClient


class RequirementSummaryGenerator:

    def __init__(self):
        self.client = LLMClient()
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

    async def generate(
        self,
        requirement: str,
        context: str = "없음",
        timeout: int = 300,
        num_predict: int | None = None
    ) -> str:

        prompt = self.prompt_template.format(
            requirement=requirement,
            context=context
        )

        response = await self.client.generate_async(
            prompt,
            timeout=timeout,
            num_predict=num_predict
        )

        print("===== SUMMARY LLM RESPONSE =====")
        print(response)
        print("================================")

        return response.strip()
