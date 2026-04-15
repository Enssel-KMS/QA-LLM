from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.core.schemas.domain.testcases import TestCase
from qa_llm.db.models import TestCaseORM


class TestCaseDBRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert_many(self, session_id: UUID, testcases: list[TestCase]) -> None:
        for testcase in testcases:
            self.upsert(session_id, testcase)

    def upsert(self, session_id: UUID, testcase: TestCase) -> TestCaseORM:
        row = self.db.get(TestCaseORM, testcase.testcase_id)
        if row is None:
            row = TestCaseORM(
                testcase_id=testcase.testcase_id,
                session_id=session_id,
                scenario_id=testcase.scenario_id,
                feature=testcase.feature,
                title=testcase.title,
                description=testcase.description,
                input_data=testcase.input_data,
                expected_status=testcase.expected_status,
                test_steps=testcase.test_steps,
                expected_result=testcase.expected_result,
                review_status=testcase.review_status,
            )
            self.db.add(row)
            return row

    

        if row.session_id != session_id:
            raise ValueError(f"Testcase '{testcase.testcase_id}' belongs to another session")

        row.scenario_id = testcase.scenario_id
        row.feature = testcase.feature
        row.title = testcase.title
        row.description = testcase.description
        row.input_data = testcase.input_data
        row.expected_status = testcase.expected_status
        row.test_steps = testcase.test_steps
        row.expected_result = testcase.expected_result
        row.review_status = testcase.review_status
        return row
    
    def list_by_session(self, session_id: UUID) -> list[TestCaseORM]:
        return (
            self.db.query(TestCaseORM)
            .filter(TestCaseORM.session_id == session_id)
            .all()
        )

