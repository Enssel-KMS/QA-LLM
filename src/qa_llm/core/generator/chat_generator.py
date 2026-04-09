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

    def generate(self, message: str) -> str:
        return self.generate_with_history(message=message, history=[], session_summary="")

    def generate_with_history(
        self,
        message: str,
        history: list[dict[str, str]],
        session_summary: Optional[str] = "",
    ) -> str:
        intent_result = analyze_intent(message)
        intent = intent_result.get("intent", "question")

        if intent == "requirement":
            return handle_requirement(message)

        prompt = self.chat_prompt.format(intent=intent, input=message)

        history_text = "\n".join(
            [f"{item.get('role', 'user')}: {item.get('content', '')}" for item in history[-20:]]
        ).strip()

        sections: list[str] = []
        if session_summary:
            sections.append(f"[Session Summary]\n{session_summary}")
        if history_text:
            sections.append(f"[Conversation History]\n{history_text}")

        sections.append(f"[Current User]\n{message}")
        sections.append(prompt)

        merged_prompt = "\n\n".join(sections)
        return llm_client.generate(merged_prompt)
