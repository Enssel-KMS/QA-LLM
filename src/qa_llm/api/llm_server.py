from fastapi import FastAPI
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
from pathlib import Path

app = FastAPI()


MODEL_NAME = "qwen2.5-14b"

base_dir = Path(__file__).resolve().parents[3]
model_path = base_dir / "models" / MODEL_NAME

temperature = 0.1
top_p = 0.9
max_tokens = 1024

print(f"모델 로딩 중... ({model_path})")

tokenizer = AutoTokenizer.from_pretrained(
    str(model_path),
    trust_remote_code=True,
    local_files_only=True
)

model = AutoModelForCausalLM.from_pretrained(
    str(model_path),
    torch_dtype=torch.float16,
    device_map="cuda",
    trust_remote_code=True,
    local_files_only=True
)

print("모델 로딩 완료")



@app.post("/generate")
def generate(request: dict):

    prompt = request["prompt"]
    num_predict = request.get("num_predict", None)

    inputs = tokenizer(prompt, return_tensors="pt")

    device = next(model.parameters()).device
    inputs = {k: v.to(device) for k, v in inputs.items()}

    max_new_tokens = num_predict if num_predict is not None else max_tokens

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_p=top_p,
            do_sample=False
        )

    text = tokenizer.decode(outputs[0], skip_special_tokens=True)
    generated_text = text[len(prompt):].strip()

    return {"result": generated_text}