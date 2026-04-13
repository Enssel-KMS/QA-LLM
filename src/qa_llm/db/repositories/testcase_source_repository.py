from __future__ import annotations

import uuid
from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.db.models import TestCaseSourceORM


class TestCaseSourceRepository:
    def __init__(self, db: Session):
        self.db = db

    def replace_sources(self, session_id: UUID, testcase_id: str, chunk_ids: list[str]) -> None:
        self.db.query(TestCaseSourceORM).filter(
            TestCaseSourceORM.session_id == session_id,
            TestCaseSourceORM.testcase_id == testcase_id,
        ).delete()

        unique_chunk_ids: list[str] = []
        seen = set()
        for chunk_id in chunk_ids:
            if chunk_id in seen:
                continue
            seen.add(chunk_id)
            unique_chunk_ids.append(chunk_id)

        for idx, chunk_id in enumerate(unique_chunk_ids):
            self.db.add(
                TestCaseSourceORM(
                    id=uuid.uuid4(),
                    session_id=session_id,
                    testcase_id=testcase_id,
                    chunk_ref_id=UUID(chunk_id),
                    source_role="primary" if idx == 0 else "secondary",
                )
            )
