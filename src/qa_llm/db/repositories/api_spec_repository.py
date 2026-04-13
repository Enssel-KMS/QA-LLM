from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.db.models import ApiSpecORM


class ApiSpecRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert_many(self, session_id: UUID, api_specs: list[dict[str, Any]]) -> list[ApiSpecORM]:
        rows = []
        for spec in api_specs:
            row = self.upsert(session_id, spec)
            rows.append(row)
        return rows
    

    def upsert(self, session_id: UUID, spec: dict[str, Any]) -> ApiSpecORM:
        row = (
            self.db.query(ApiSpecORM)
            .filter(
                ApiSpecORM.session_id == session_id,  
                ApiSpecORM.endpoint == spec["endpoint"],
                ApiSpecORM.method == spec["method"],
            )
            .first()
        )


        if row is None:
            row = ApiSpecORM(
                session_id=session_id,
                endpoint=spec["endpoint"],
                method=spec["method"],
                headers=spec.get("headers"),
                request_example=spec.get("request_example"),
                expected_status=spec.get("expected_status"),
            )
            self.db.add(row)
            return row

        row.headers = spec.get("headers")
        row.request_example = spec.get("request_example")
        row.expected_status = spec.get("expected_status")
        return row
