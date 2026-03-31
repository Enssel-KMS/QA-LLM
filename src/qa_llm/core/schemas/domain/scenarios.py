from typing import Optional
from pydantic import BaseModel
from qa_llm.core.schemas.common.base import TimeStampMixin


class Scenario(TimeStampMixin):
    scenario_id: str
    requirement_id: str
    api_id: Optional[int] = None

    title: str
    description: str
    test_perspective: str