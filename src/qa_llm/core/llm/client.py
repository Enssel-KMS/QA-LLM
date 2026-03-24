from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
import json
import os
from pathlib import Path

class LLMClient:
    def __init__(
        self,
        model="qwen2.5-14b",
        temperature: float = 0.1,
        top_p: float = 0.9,
        max_tokens: int = 1024,
    ):
        # 프로젝트 루트 기준 models 경로 생성
        base_dir = Path(__file__).resolve().parents[4]

        self.model_path = base_dir / "models" / model

        self.temperature = temperature
        self.top_p = top_p
        self.max_tokens = max_tokens

        self.tokenizer = None
        self.model = None

    def load_model(self): # 모델을 gpu에 올리는 단계 
        if self.model is not None: # 이미 모델이 있으면 다시 로딩하지 않음 
            return

        print(f"모델 로딩 중... ({self.model_path})")

        model_path_str = str(self.model_path) # 문자열로 변환 

        self.tokenizer = AutoTokenizer.from_pretrained( # 텍스트 -> 토큰 변환기 로딩) 
            model_path_str,
            trust_remote_code=True,
            local_files_only=True # 로컬에서만 로딩 
        )

        self.model = AutoModelForCausalLM.from_pretrained(  # 모델 weight + 구조를 메모리에 올림
            model_path_str,
            torch_dtype=torch.float16,
            device_map="cuda",
            trust_remote_code=True,
            local_files_only=True
        )

        print("모델 로딩 완료")

    def generate(
        self,
        prompt: str,
        timeout: int | None = None,
        num_predict: int | None = None
    ) -> str:
        self.load_model() # 모델 준비 

        inputs = self.tokenizer(prompt, return_tensors="pt") # 텍스트 -> 숫자 

        device = next(self.model.parameters()).device
        inputs = {k: v.to(device) for k, v in inputs.items()}

        max_tokens = num_predict if num_predict is not None else self.max_tokens # 출력 길이 제어

        with torch.no_grad(): # inference 전용
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_tokens,
                temperature=self.temperature,
                top_p=self.top_p,
                do_sample=False
            )

        text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)

        generated_text = text[len(prompt):].strip()

        return generated_text

    def generate_json(self, prompt: str) -> dict | None: # LLM 출력을 -> json으로 변환 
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