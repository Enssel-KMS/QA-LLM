import os

import httpx
import requests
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
        num_predict: int = 256,
        seed: int | None = 42,
        provider: str | None = None,
    ):
        self.model = model or os.getenv("LLM_MODEL", "qwen3.5:35b")
        self.base_url = (base_url or os.getenv("LLM_BASE_URL", "http://127.0.0.1:11434")).rstrip("/")
        self.provider = (provider or os.getenv("LLM_PROVIDER", "ollama")).lower()
        self.ollama_think = os.getenv("OLLAMA_THINK", "false").lower() == "true"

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

        try:
            if self.provider == "ollama":
                return self._generate_ollama(prompt, options, timeout)
            return self._generate_openai_compat(prompt, options, timeout)

        except requests.exceptions.ConnectionError:
            raise RuntimeError(
                f"LLM server connection failed: provider={self.provider}, base_url={self.base_url}"
            )
        except requests.exceptions.Timeout:
            raise RuntimeError("LLM request timed out while waiting for model response.")
        except RuntimeError:
            raise
        except Exception as e:
            raise RuntimeError(f"LLM request failed: {str(e)}")

    async def generate_async(self, prompt: str, timeout: int = 300, num_predict: int | None = None) -> str:
        options = self.options.copy()
        if num_predict is not None:
            options["num_predict"] = num_predict

        try:
            if self.provider == "ollama":
                return await self._generate_ollama_async(prompt, options, timeout)
            return await self._generate_openai_compat_async(prompt, options, timeout)

        except httpx.ConnectError:
            raise RuntimeError(
                f"LLM server connection failed: provider={self.provider}, base_url={self.base_url}"
            )
        except httpx.TimeoutException:
            raise RuntimeError("LLM request timed out while waiting for model response.")
        except RuntimeError:
            raise
        except Exception as e:
            raise RuntimeError(f"LLM request failed: {str(e)}")

    def _generate_ollama(self, prompt: str, options: dict, timeout: int) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": -1,
            "think": self.ollama_think,
        }
        if options:
            payload["options"] = options

        response = requests.post(url, json=payload, timeout=timeout)
        if not response.ok:
            raise RuntimeError(
                f"Ollama HTTP {response.status_code}\n"
                f"URL: {url}\n"
                f"Payload: {payload}\n"
                f"Response: {response.text}"
            )

        result = response.json()

        content = result.get("response", "")
        if not content:
            message = result.get("message", {}) if isinstance(result, dict) else {}
            content = message.get("content", "") if isinstance(message, dict) else ""

        if not content:
            if result.get("thinking") and result.get("done_reason") == "length":
                raise RuntimeError(
                    "Ollama returned only thinking text and hit token limit before final response. "
                    "Set OLLAMA_THINK=false and reduce prompt size or increase num_predict."
                )
            raise RuntimeError(f"Empty response content from Ollama: {result}")

        return content

    async def _generate_ollama_async(self, prompt: str, options: dict, timeout: int) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": -1,
            "think": self.ollama_think,
        }
        if options:
            payload["options"] = options

        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload)
            if not response.is_success:
                raise RuntimeError(
                    f"Ollama HTTP {response.status_code}\n"
                    f"URL: {url}\n"
                    f"Payload: {payload}\n"
                    f"Response: {response.text}"
                )
            result = response.json()

        content = result.get("response", "")
        if not content:
            message = result.get("message", {}) if isinstance(result, dict) else {}
            content = message.get("content", "") if isinstance(message, dict) else ""

        if not content:
            if result.get("thinking") and result.get("done_reason") == "length":
                raise RuntimeError(
                    "Ollama returned only thinking text and hit token limit before final response. "
                    "Set OLLAMA_THINK=false and reduce prompt size or increase num_predict."
                )
            raise RuntimeError(f"Empty response content from Ollama: {result}")

        return content

    def _generate_openai_compat(self, prompt: str, options: dict, timeout: int) -> str:
        url = f"{self.base_url}/v1/chat/completions"
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
            "temperature": options.get("temperature", 0.2),
            "top_p": options.get("top_p", 0.9),
            "max_tokens": options.get("num_predict", 512),
        }
        if "seed" in options:
            payload["seed"] = options["seed"]

        response = requests.post(url, headers=self.headers, json=payload, timeout=timeout)
        response.raise_for_status()

        result = response.json()
        return result["choices"][0]["message"]["content"]

    async def _generate_openai_compat_async(self, prompt: str, options: dict, timeout: int) -> str:
        url = f"{self.base_url}/v1/chat/completions"
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
            "temperature": options.get("temperature", 0.2),
            "top_p": options.get("top_p", 0.9),
            "max_tokens": options.get("num_predict", 512),
        }
        if "seed" in options:
            payload["seed"] = options["seed"]

        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, headers=self.headers, json=payload)
            response.raise_for_status()
            result = response.json()

        return result["choices"][0]["message"]["content"]

    def get_generation_config(self) -> dict:
        return {
            "provider": self.provider,
            "model": self.model,
            "base_url": self.base_url,
            "options": self.options,
        }


if __name__ == "__main__":
    llm = LLMClient()
    result = llm.generate('{"ping":"pong"}')
    print(result)
