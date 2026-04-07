from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.db.models import TestCaseValidationORM


class TestCaseValidationRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert_many(self, session_id: UUID, validation_results: list[dict]) -> None:
        for result in validation_results:
            self.upsert(session_id, result)

    def upsert(self, session_id: UUID, result: dict) -> TestCaseValidationORM:
        testcase_id = result["testcase_id"]
        validation_id = result.get("validation_id") or f"VAL-{testcase_id}"
        score = self._normalize_score(result.get("score"))

        row = self.db.get(TestCaseValidationORM, validation_id)
        if row is None:
            row = TestCaseValidationORM(
                validation_id=validation_id,
                session_id=session_id,
                testcase_id=testcase_id,
                expected_result_testable=bool(result.get("expected_result_testable", False)),
                steps_executable=bool(result.get("steps_executable", False)),
                input_valid=bool(result.get("input_valid", False)),
                status_valid=bool(result.get("status_valid", False)),
                score=score,
                decision=str(result.get("decision", "FAIL")),
                issues=result.get("issues"),
            )
            self.db.add(row)
            return row

        if row.session_id != session_id:
            raise ValueError(f"Validation '{validation_id}' belongs to another session")

        row.testcase_id = testcase_id
        row.expected_result_testable = bool(result.get("expected_result_testable", False))
        row.steps_executable = bool(result.get("steps_executable", False))
        row.input_valid = bool(result.get("input_valid", False))
        row.status_valid = bool(result.get("status_valid", False))
        row.score = score
        row.decision = str(result.get("decision", "FAIL"))
        row.issues = result.get("issues")
        return row

    @staticmethod
    def _normalize_score(score: object) -> float | None:
        if score is None:
            return None
        try:
            value = float(score)
        except (TypeError, ValueError):
            return None
        if value < 0:
            value = 0.0
        if value > 5:
            value = 5.0
        return round(value, 2)
