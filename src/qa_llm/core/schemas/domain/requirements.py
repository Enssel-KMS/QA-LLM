from typing import Optional
from pydantic import BaseModel
from qa_llm.core.schemas.common.base import TimeStampMixin


class Requirement(TimeStampMixin):
    requirement_id: str
    title: Optional[str] = None
    description: str
    version_no: int = 1