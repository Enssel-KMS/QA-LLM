from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from qa_llm.api.deps import ensure_session_exists
from qa_llm.db.models import ChunkORM, ScenarioORM, TestCaseORM, TestCaseSourceORM, TestCaseValidationORM
from qa_llm.db.session import get_db


router = APIRouter(tags=["testcases"])


def _to_float(value):
    if isinstance(value, Decimal):
        return float(value)
    return value


def _serialize_testcase(tc: TestCaseORM, requirement_id: str | None) -> dict:
    return {
        "testcase_id": tc.testcase_id,
        "requirement_id": requirement_id,
        "scenario_id": tc.scenario_id,
        "feature": tc.feature,
        "title": tc.title,
        "description": tc.description,
        "input_data": tc.input_data,
        "expected_status": tc.expected_status,
        "test_steps": tc.test_steps,
        "expected_result": tc.expected_result,
        "review_status": tc.review_status,
        "created_at": tc.created_at,
        "updated_at": tc.updated_at,
    }


@router.get("/testcases/{testcase_id}")
def get_testcase_detail(testcase_id: str, session_id: UUID, db: Session = Depends(get_db)) -> dict:
    ensure_session_exists(db, session_id)
    tc = (
        db.query(TestCaseORM)
        .filter(
            TestCaseORM.session_id == session_id,
            TestCaseORM.testcase_id == testcase_id,
        )
        .first()
    )
    if tc is None:
        raise HTTPException(status_code=404, detail="Testcase not found")

    scenario = (
        db.query(ScenarioORM)
        .filter(
            ScenarioORM.session_id == session_id,
            ScenarioORM.scenario_id == tc.scenario_id,
        )
        .first()
    )
    requirement_id = scenario.requirement_id if scenario else None

    validation = (
        db.query(TestCaseValidationORM)
        .filter(
            TestCaseValidationORM.session_id == session_id,
            TestCaseValidationORM.testcase_id == testcase_id,
        )
        .first()
    )

    source_rows = (
        db.query(TestCaseSourceORM, ChunkORM)
        .join(ChunkORM, ChunkORM.id == TestCaseSourceORM.chunk_ref_id)
        .filter(
            TestCaseSourceORM.session_id == session_id,
            ChunkORM.session_id == session_id,
            TestCaseSourceORM.testcase_id == testcase_id,
        )
        .all()
    )

    sources = [
        {
            "id": str(source.id),
            "testcase_id": source.testcase_id,
            "chunk_ref_id": str(source.chunk_ref_id),
            "source_role": source.source_role,
            "created_at": source.created_at,
            "chunk": {
                "id": str(chunk.id),
                "chunk_id": str(chunk.chunk_id),
                "document_id": str(chunk.document_id),
                "source_file_name": chunk.source_file_name,
                "source_file_path": chunk.source_file_path,
                "source_file_type": chunk.source_file_type,
                "file_hash": chunk.file_hash,
                "chunk_index": chunk.chunk_index,
                "page_no": chunk.page_no,
                "sheet_name": chunk.sheet_name,
                "heading": chunk.heading,
                "chunk_text": chunk.chunk_text,
                "created_at": chunk.created_at,
            },
        }
        for source, chunk in source_rows
    ]

    validation_data = None
    if validation is not None:
        validation_data = {
            "validation_id": validation.validation_id,
            "testcase_id": validation.testcase_id,
            "expected_result_testable": validation.expected_result_testable,
            "steps_executable": validation.steps_executable,
            "input_valid": validation.input_valid,
            "status_valid": validation.status_valid,
            "score": _to_float(validation.score),
            "decision": validation.decision,
            "issues": validation.issues,
            "created_at": validation.created_at,
        }

    return {
        "session_id": str(session_id),
        "testcase": _serialize_testcase(tc, requirement_id),
        "validation": validation_data,
        "sources": sources,
    }


@router.get("/requirements/{requirement_id}/testcases")
def list_requirement_testcases(requirement_id: str, session_id: UUID, db: Session = Depends(get_db)) -> dict:
    ensure_session_exists(db, session_id)
    rows = (
        db.query(TestCaseORM)
        .join(ScenarioORM, ScenarioORM.scenario_id == TestCaseORM.scenario_id)
        .filter(
            TestCaseORM.session_id == session_id,
            ScenarioORM.session_id == session_id,
            ScenarioORM.requirement_id == requirement_id,
        )
        .order_by(TestCaseORM.created_at.desc())
        .all()
    )

    testcase_ids = [row.testcase_id for row in rows]

    validations = (
        db.query(TestCaseValidationORM)
        .filter(
            TestCaseValidationORM.session_id == session_id,
            TestCaseValidationORM.testcase_id.in_(testcase_ids),
        )
        .all()
        if testcase_ids
        else []
    )
    validation_map = {row.testcase_id: row for row in validations}

    return {
        "session_id": str(session_id),
        "requirement_id": requirement_id,
        "count": len(rows),
        "testcases": [
            {
                **_serialize_testcase(row, requirement_id),
                "validation": (
                    {
                        "validation_id": validation_map[row.testcase_id].validation_id,
                        "score": _to_float(validation_map[row.testcase_id].score),
                        "decision": validation_map[row.testcase_id].decision,
                    }
                    if row.testcase_id in validation_map
                    else None
                ),
            }
            for row in rows
        ],
    }

@router.get("/testcases")
def list_testcases(session_id: UUID, db: Session = Depends(get_db)) -> dict:
    ensure_session_exists(db, session_id)

    rows = (
        db.query(TestCaseORM, ScenarioORM)  
        .join(ScenarioORM, ScenarioORM.scenario_id == TestCaseORM.scenario_id)  
        .filter(
            TestCaseORM.session_id == session_id,
            ScenarioORM.session_id == session_id,  
        )
        .order_by(TestCaseORM.created_at.desc())
        .all()
    )

    return {
        "session_id": str(session_id),
        "count": len(rows),
        "testcases": [
            _serialize_testcase(
                tc=row[0], 
                requirement_id=row[1].requirement_id  
            )
            for row in rows
        ],
    }
