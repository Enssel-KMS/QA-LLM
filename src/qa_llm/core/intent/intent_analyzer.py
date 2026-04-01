import os
from qa_llm.core.llm.singleton import llm_client
from qa_llm.core.intent.rule_classifier import classify_by_rule

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
PROMPT_PATH = os.path.join(BASE_DIR, "prompts", "intent_prompt.txt")


def load_prompt():
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def analyze_intent(text: str) -> dict:

    rule_result = classify_by_rule(text)

    if rule_result == "chitchat":
        return {
            "intent" : "chitchat",
            "confidence": 1.0
        }

    prompt_template = load_prompt()
    prompt = prompt_template.replace("{input}", text)

    result = llm_client.generate(prompt)
    parsed = llm_client.safe_parse(result)

    return parsed or {
        "intent": "question", 
        "confidence": 0.0
    }  