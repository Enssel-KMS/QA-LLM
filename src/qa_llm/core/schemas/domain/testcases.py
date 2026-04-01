from typing import List, Optional
from pydantic import BaseModel
from qa_llm.core.schemas.common.base import TimeStampMixin


class TestCase(TimeStampMixin):
    testcase_id: str
    scenario_id: str  

    feature: Optional[str] = None

    title: str
    description: Optional[str] = None

    input_data: Optional[dict] = None
    expected_status: Optional[int] = None

    test_steps: List[str]
    expected_result: List[str]

    review_status: str = "draft"