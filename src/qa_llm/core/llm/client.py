import requests


class LLMClient:
    def __init__(
        self,
        model: str = "Qwen3.5-27B-GPTQ-Int4",
        base_url: str = "http://localhost:8001",
        *,
        api_key: str = "local",
        temperature: float = 0.2,
        top_p: float = 0.9,
        num_predict: int = 2048,
        seed: int | None = 42,
    ):
        self.model = model
        self.url = f"{base_url}/v1/chat/completions"
        
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        self.options = {
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": num_predict,
        }

        if seed is not None:
            self.options["seed"] = seed


    def generate(self, prompt: str, timeout: int = 300, num_predict: int | None = None) -> str:

        options = self.options.copy()

        if num_predict is not None:
            options["max_tokens"] = num_predict

        payload = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "response_format": {"type": "json_object"},
            "extra_body": {
                "reasoning": False
            },
            **options
        }

        try:
            response = requests.post(
                self.url,
                headers=self.headers,
                json=payload,
                timeout=timeout
            )

            response.raise_for_status()

            result = response.json()

            return result["choices"][0]["message"]["content"]

        except requests.exceptions.ConnectionError:
            raise RuntimeError(
                "vLLM 서버에 연결할 수 없습니다. "
                "먼저 vLLM 서버가 실행 중인지 확인하세요."
            )

        except requests.exceptions.Timeout:
            raise RuntimeError("vLLM 호출 타임아웃: 모델 응답이 지연되고 있습니다.")

        except Exception as e:
            raise RuntimeError(f"vLLM 호출 실패: {str(e)}")


    def get_generation_config(self) -> dict:
        return {
            "model": self.model,
            "url": self.url,
            "options": self.options
        }

if __name__ == "__main__":
    llm = LLMClient()

    prompt = "연결 테스트"

    result = llm.generate(prompt)

    print(result)