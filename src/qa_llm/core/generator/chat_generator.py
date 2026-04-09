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

    def generate(self, message: str, session_id: str = "") -> dict:
        """
        반환: {"answer": str, "requirement": str | None}
        requirement는 이번 요청에서 새로 저장된 요구사항, 없으면 None
        """
        intent_result = analyze_intent(message)
        intent = intent_result.get("intent", "question")

        print(f"[ChatGenerator] intent = {intent}")

        if intent == "requirement":
            answer, captured = handle_requirement(session_id, message)
            return {"answer": answer, "requirement": captured}

        prompt = self.chat_prompt.format(
            intent=intent,
            input=message
        )

        print("[ChatGenerator] prompt 생성 완료")

        return {"answer": llm_client.generate(prompt), "requirement": None}