from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.db.models import ExportORM


class ExportRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        session_id: UUID,
        export_type: str,
        file_path: str,
        row_count: int,
        exported_by: str | None = None,
        export_context: dict[str, Any] | None = None,
    ) -> ExportORM:
        path_obj = Path(file_path)
        row = ExportORM(
            export_id=uuid.uuid4(),
            session_id=session_id,
            export_type=export_type,
            file_name=path_obj.name,
            file_path=str(path_obj),
            row_count=row_count,
            exported_by=exported_by,
            export_context=export_context or {},
        )
        self.db.add(row)
        return row

    def list_recent(self, session_id: UUID, limit: int = 50) -> list[ExportORM]:
        return (
            self.db.query(ExportORM)
            .filter(ExportORM.session_id == session_id)
            .order_by(ExportORM.created_at.desc())
            .limit(limit)
            .all()
        )
