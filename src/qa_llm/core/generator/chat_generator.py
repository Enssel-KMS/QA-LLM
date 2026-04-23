import os
from typing import Optional

from qa_llm.core.intent.intent_analyzer import analyze_intent
from qa_llm.core.llm.singleton import llm_client
from qa_llm.core.requirement.handler import handle_requirement, is_requirement_delete_command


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

    def generate_with_history(
        self,
        message: str,
        history: list[dict[str, str]],
        session_summary: Optional[str] = None,
        session_id: str = "",
    ) -> dict:
        """
        반환: {"answer": str, "requirement": str | None}
        requirement는 이번 요청에서 새로 저장된 요구사항, 없으면 None
        """
        if is_requirement_delete_command(message):
            answer, captured, req_id, deleted = handle_requirement(session_id, message)
            return {"answer": answer, "requirement": captured, "requirement_id": req_id, "requirement_deleted": deleted}

        intent_result = analyze_intent(message)
        intent = intent_result.get("intent", "question")

        if intent == "chitchat":
            return {
                    "answer": "QA 업무와 관련된 질문만 도와드릴 수 있습니다. QA 관련 내용을 입력해주세요.",
                    "requirement": None,
                    "requirement_deleted": False,
                    }   
        
        if intent == "requirement":
            answer, captured, req_id, deleted = handle_requirement(session_id, message)
            return {"answer": answer, "requirement": captured, "requirement_id": req_id, "requirement_deleted": deleted}

        prompt = self.chat_prompt.format(intent=intent, input=message)

        history_text = "\n".join(
            f"{item.get('role', 'user')}: {item.get('content', '')}"
            for item in history[-20:]
        ).strip()

        sections: list[str] = []
        if session_summary:
            sections.append(f"[Session Summary]\n{session_summary}")
        if history_text:
            sections.append(f"[Conversation History]\n{history_text}")

        sections.append(f"[Current User]\n{message}")
        sections.append(prompt)

        merged_prompt = "\n\n".join(sections)
        return {"answer": llm_client.generate(merged_prompt), "requirement": None, "requirement_deleted": False}

    def generate(self, message: str) -> dict:
        return self.generate_with_history(message=message, history=[], session_summary=None)
