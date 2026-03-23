from pydantic import BaseModel
from typing import List, Optional


class TestCase(BaseModel):

    testcase_id: Optional[str] = None
    requirement_id: str
    scenario_id: str

    feature: Optional[str] = None
    priority: Optional[str] = None

    title: str
    description: str

    steps: List[str]
    test_data: Optional[str] = None

    expected_result: str