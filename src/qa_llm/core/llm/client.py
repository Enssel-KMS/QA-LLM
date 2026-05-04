import os

import httpx
import requests
import json
import time
from dotenv import load_dotenv

load_dotenv()


class LLMClient:

    def __init__(
        self,
        model: str | None = None,
        base_url: str | None = None,
        *,
        api_key: str = "local",
        temperature: float = 0.2,
        top_p: float = 0.9,
        num_predict: int = 2048,
        seed: int | None = 42,
        provider: str | None = None,
    ):
        self.model = model or os.getenv("LLM_MODEL", "qwen3.5:35b")
        self.base_url = (base_url or os.getenv("LLM_BASE_URL", "http://127.0.0.1:11434")).rstrip("/")
        self.provider = (provider or os.getenv("LLM_PROVIDER", "ollama")).lower()
        self.ollama_think = os.getenv("OLLAMA_THINK", "false").lower() == "true"
        self.ollama_keep_alive = -1
        self.ollama_num_ctx = 65536
        self.ollama_timeout = 1800

        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        self.options = {
            "temperature": temperature,
            "top_p": top_p,
            "num_predict": num_predict,
        }

        if seed is not None:
            self.options["seed"] = seed

    def generate(self, prompt: str, timeout: int = 300, num_predict: int | None = None) -> str:
        options = self.options.copy()
        if num_predict is not None:
            options["num_predict"] = num_predict
        
        if self.provider == "ollama":
            timeout = max(timeout, self.ollama_timeout)
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "think": self.ollama_think,
                "keep_alive": self.ollama_keep_alive,
                "options": {
                    "temperature": options.get("temperature", 0.2),
                    "top_p": options.get("top_p", 0.9),
                    "num_predict": options.get("num_predict", 3000),
                    "num_ctx": self.ollama_num_ctx,
                },
            }
            if options.get("seed") is not None:
                payload["options"]["seed"] = options["seed"]

            start = time.time()

            res = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=timeout
            )

            print(f"LLM response time: {time.time() - start:.2f}s")

            res.raise_for_status()

            data = res.json()

            result = data.get("response", "")

            if not result:
                print("LLM result empty")
                return ""

            return result

        elif self.provider == "local":
            payload = {
                "prompt": prompt,
                "num_predict": options.get("num_predict", 3000)
            }

            start = time.time()

            res = requests.post(
                f"{self.base_url}/generate",
                json=payload,
                timeout=timeout
            )

            print(f"LLM response time: {time.time() - start:.2f}s")

            res.raise_for_status()

            data = res.json()
            print(" [LLM SERVER RAW JSON]:", data)

            result = data.get("result")

            if not result:
                print("LLM result empty")
                return ""

            return result

        else:
            raise ValueError(f"지원하지 않는 LLM provider: {self.provider}")
    

    async def generate_async(
        self,
        prompt: str,
        timeout: int = 300,
        num_predict: int | None = None
    ) -> str:
        from fastapi.concurrency import run_in_threadpool

        return await run_in_threadpool(
            self.generate,
            prompt,
            timeout,
            num_predict
        )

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
                print("JSON not found")
                print(text)
                return None

            json_str = text[start:end]

            return json.loads(json_str)

        except Exception as e:
            print("JSON parse failed:", e)
            print("RAW:", text)
            return None

