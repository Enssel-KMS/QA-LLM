from typing import List
from qa_llm.core.schemas.domain.testcases import TestCase


class TestCaseValidator:

    def __init__(self):
        self.min_steps = 2

    def validate(self, testcase: TestCase) -> dict:

        errors: List[str] = []

        if not testcase.title:
            errors.append("title이 비어 있습니다")

        if not testcase.description:
            errors.append("description이 비어 있습니다")

        if not testcase.test_steps:
            errors.append("steps가 없습니다")

        elif len(testcase.test_steps) < self.min_steps:
            errors.append("steps 개수가 부족합니다")

        if not testcase.expected_result:
            errors.append("expected_result가 없습니다")

        return {
            "valid": len(errors) == 0,
            "errors": errors
        }