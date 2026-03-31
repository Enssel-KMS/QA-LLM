from typing import Optional, List, Dict
from pydantic import BaseModel
from datetime import datetime


class TestCaseValidation(BaseModel):
    validation_id: str
    testcase_id: str

    expected_result_testable: bool
    steps_executable: bool
    input_valid: bool
    status_valid: bool

    score: float
    decision: str

    issues: Optional[List[Dict]] = None

    created_at: Optional[datetime] = None