import requests
import json


class LLMClient:

    def __init__(
        self,
        base_url: str = "http://localhost:8001"
    ):
        self.url = f"{base_url}/generate"

    def generate(
        self,
        prompt: str,
        timeout: int | None = None,
        num_predict: int | None = None
    ) -> str:

        payload = {
            "prompt": prompt,
            "num_predict": num_predict
        }

        res = requests.post(
            self.url,
            json=payload,
            timeout=timeout
        )

        res.raise_for_status()

        return res.json()["result"]

    def generate_json(self, prompt: str) -> dict | None:
        text = self.generate(prompt)
        return self.safe_parse(text)

    @staticmethod
    def safe_parse(text: str):
        try:
            start = text.find("{")
            end = text.rfind("}") + 1
            return json.loads(text[start:end])
        except Exception as e:
            print("❌ JSON 파싱 실패:", e)
            return None