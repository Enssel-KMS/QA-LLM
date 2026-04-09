from typing import Optional

from qa_llm.core.schemas.common.base import TimeStampMixin


class ChatMessage(TimeStampMixin):
    message_id: str
    session_id: str
    role: str
    content: str
