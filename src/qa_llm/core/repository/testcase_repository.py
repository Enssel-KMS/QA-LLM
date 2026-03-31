from typing import List, Dict

from qa_llm.core.schemas.domain.testcases import TestCase


class TestCaseRepository:

    def __init__(self):
        # 메모리 저장 (임시)
        self._store: Dict[str, TestCase] = {}

    def save_draft(self, testcase: TestCase) -> TestCase:
        """
        파일 저장 대신 메모리에 저장
        """
        tc_id = testcase.testcase_id
        self._store[tc_id] = testcase
        return testcase

    def list_drafts(self) -> List[str]:
        """
        현재 저장된 TestCase ID 목록
        """
        return list(self._store.keys())

    def load_draft(self, tc_id: str) -> TestCase:
        """
        메모리에서 조회
        """
        if tc_id not in self._store:
            raise FileNotFoundError(f"Draft not found: {tc_id}")

        return self._store[tc_id]