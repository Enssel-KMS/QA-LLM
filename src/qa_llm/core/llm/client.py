import requests
import json
import time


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
            "num_predict": num_predict if num_predict is not None else 3000
        }

        start = time.time()

        res = requests.post(
            self.url,
            json=payload,
             timeout=timeout or 300
        )

        print(f"⏱ LLM 응답 시간: {time.time() - start:.2f}s")

        res.raise_for_status()

        data = res.json()
        print(" [LLM SERVER RAW JSON]:", data)

        result = data.get("result")

        if not result:
            print("❌ LLM 결과 없음")
            return ""

        return result

    def generate_json(self, prompt: str) -> dict | None:
        text = self.generate(prompt)
        return self.safe_parse(text)

    @staticmethod
    def safe_parse(text: str):
        try:
            text = text.strip()  

            start = text.find("{")
            end = text.rfind("}") + 1

            if start == -1 or end == 0:
                print("❌ JSON 없음")
                print(text)
                return None

            json_str = text[start:end]

            return json.loads(json_str)

        except Exception as e:
            print("❌ JSON 파싱 실패:", e)
            print("📄 RAW:", text)
            return None