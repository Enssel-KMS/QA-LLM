from pydantic import BaseModel
from typing import List
from .testcase import TestCase


class TestCaseList(BaseModel):
    testcases: List[TestCase]