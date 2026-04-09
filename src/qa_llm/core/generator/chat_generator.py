import os
from typing import Optional

from qa_llm.core.intent.intent_analyzer import analyze_intent
from qa_llm.core.llm.singleton import llm_client
from qa_llm.core.requirement.handler import handle_requirement


class ChatGenerator:
    def __init__(self):
        self.chat_prompt = self._load_prompt()

    def _load_prompt(self):
        path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "prompts",
            "chat_prompt.txt",
        )
        path = os.path.abspath(path)

        with open(path, encoding="utf-8") as f:
            return f.read()

    def generate(self, message: str, session_id: str = "") -> dict:
        intent_result = analyze_intent(message)
        intent = intent_result.get("intent", "question")

        prompt = self.chat_prompt.format(
            intent=intent,
            input=message
        )

        history = self._load_history(session_id) 
        session_summary = self._load_summary(session_id)  

        sections: list[str] = []

        if session_summary:
            sections.append(f"[Session Summary]\n{session_summary}")

        if history:
            sections.append(f"[Conversation History]\n{history}")

        sections.append(f"[Current User]\n{message}")
        sections.append(prompt)

        merged_prompt = "\n\n".join(sections)

        llm_answer = llm_client.generate(merged_prompt)

        return {
            "answer": llm_answer,
            "requirement": None
        }