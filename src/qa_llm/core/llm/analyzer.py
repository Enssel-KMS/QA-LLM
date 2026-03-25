import os
from qa_llm.core.llm.singleton import llm_client

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
PROMPT_PATH = os.path.join(BASE_DIR, "prompts", "intent_prompt.txt")


def load_prompt():
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def analyze_intent(text: str) -> dict:
    prompt_template = load_prompt()
    prompt = prompt_template.replace("{input}", text)

    result = llm_client.generate(prompt)
    parsed = llm_client.safe_parse(result)

    return parsed or {"intent": "question"}  # fallback