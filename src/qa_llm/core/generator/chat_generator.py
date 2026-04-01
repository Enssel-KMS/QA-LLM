import os
from qa_llm.core.intent.intent_analyzer import analyze_intent
from qa_llm.core.requirement.handler import handle_requirement
from qa_llm.core.llm.singleton import llm_client


class ChatGenerator:

    def __init__(self):
        self.chat_prompt = self._load_prompt()

    def _load_prompt(self):
        path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "prompts",
            "chat_prompt.txt"
        )
        path = os.path.abspath(path)

        with open(path, encoding="utf-8") as f:
            return f.read()

    def generate(self, message: str) -> str:

        # intent 분석 
        intent_result = analyze_intent(message)
        intent = intent_result.get("intent", "question")

        print(f"[ChatGenerator] intent = {intent}")

        #  requirement
        if intent == "requirement":
            return handle_requirement(message)

        # 나머지는 LLM 응답 생성 
        prompt = self.chat_prompt.format(
            intent=intent,
            input=message
        )

        print("[ChatGenerator] prompt 생성 완료")

        # LLM 호출
        return llm_client.generate(prompt)