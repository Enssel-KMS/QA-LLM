from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from qa_llm.core.exporter.excel_exporter import ExcelExporter
from qa_llm.core.repository.testcase_repository import TestCaseRepository
from qa_llm.db.repositories.export_repository import ExportRepository
from qa_llm.db.session import SessionLocal


router = APIRouter(prefix="/exports", tags=["exports"])


class ExportRequest(BaseModel):
    testcase_ids: list[str] = Field(default_factory=list)
    export_type: str = "xlsx"
    exported_by: str | None = None
    export_context: dict[str, Any] | None = None


@router.post("")
def create_export(req: ExportRequest) -> dict:
    testcase_repo = TestCaseRepository()
    testcases = testcase_repo.get_many_by_ids(req.testcase_ids)
    if not testcases:
        raise HTTPException(status_code=404, detail="No testcases found for export")

    export_type = req.export_type.lower().strip()
    if export_type not in {"xlsx", "csv"}:
        raise HTTPException(status_code=400, detail="export_type must be xlsx or csv")

    if export_type == "xlsx":
        exporter = ExcelExporter()
        file_path = exporter.export_to_excel(testcases)
    else:
        export_dir = Path(__file__).resolve().parents[4] / "project_data" / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)
        filename = f"testcases_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        file_path = export_dir / filename

        with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["testcase_id", "scenario_id", "feature", "title", "description", "expected_status", "test_steps", "expected_result", "review_status"])
            for tc in testcases:
                writer.writerow(
                    [
                        tc.testcase_id,
                        tc.scenario_id,
                        tc.feature or "",
                        tc.title,
                        tc.description or "",
                        tc.expected_status if tc.expected_status is not None else "",
                        " | ".join(tc.test_steps or []),
                        tc.expected_result,
                        tc.review_status,
                    ]
                )

    with SessionLocal() as db:
        export_repo = ExportRepository(db)
        row = export_repo.create(
            export_type=export_type,
            file_path=str(file_path),
            row_count=len(testcases),
            exported_by=req.exported_by,
            export_context=req.export_context,
        )
        db.commit()

    return {
        "export_id": str(row.export_id),
        "export_type": row.export_type,
        "file_name": row.file_name,
        "file_path": row.file_path,
        "row_count": row.row_count,
        "created_at": row.created_at,
    }


@router.get("")
def list_exports(limit: int = 20) -> dict:
    with SessionLocal() as db:
        export_repo = ExportRepository(db)
        rows = export_repo.list_recent(limit=limit)

    return {
        "count": len(rows),
        "exports": [
            {
                "export_id": str(row.export_id),
                "export_type": row.export_type,
                "file_name": row.file_name,
                "file_path": row.file_path,
                "row_count": row.row_count,
                "exported_by": row.exported_by,
                "export_context": row.export_context,
                "created_at": row.created_at,
            }
            for row in rows
        ],
    }
