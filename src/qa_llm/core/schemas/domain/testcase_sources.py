from typing import Optional
from pydantic import BaseModel
from datetime import datetime


class TestCaseSource(BaseModel):
    id: str
    testcase_id: str
    chunk_id: str

    source_role: Optional[str] = "primary"
    created_at: Optional[datetime] = None