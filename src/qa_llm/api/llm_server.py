from fastapi import FastAPI
import requests

app = FastAPI()

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen3.5:35b"

temperature = 0.1
top_p = 0.9
max_tokens = 3000


@app.post("/generate")
def generate(request: dict):
    # 입력 파라미터
    prompt = request["prompt"]
    num_predict = request.get("num_predict", max_tokens)

    # Ollama generate 호출
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False,
            "think": False,
            "options": {
                "temperature": temperature,
                "top_p": top_p,
                "num_predict": num_predict,
            },
        },
        timeout=500,
    )

    response.raise_for_status()

    data = response.json()
    result = data.get("response", "").strip()

    if not result:
        print("Ollama response is empty, done_reason:", data.get("done_reason"))
        return {"result": ""}

    return {"result": result}
