from __future__ import annotations

import json
from datetime import datetime
from decimal import Decimal
from typing import Any, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from qa_llm.api.deps import ensure_session_exists
from qa_llm.db.models import ChunkORM, ScenarioORM, TestCaseORM, TestCaseSourceORM, TestCaseValidationORM, ApiSpecORM
from qa_llm.db.session import get_db
from pydantic import BaseModel


router = APIRouter(tags=["testcases"])


def _to_float(value):
    if isinstance(value, Decimal):
        return float(value)
    return value


def _parse_request_example(raw: str | None) -> dict | None:
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else None
    except (json.JSONDecodeError, TypeError):
        return None


def _serialize_testcase(tc: TestCaseORM, requirement_id: str | None, api_spec: ApiSpecORM | None = None) -> dict:
    return {
        "testcase_id": tc.testcase_id,
        "requirement_id": requirement_id,
        "scenario_id": tc.scenario_id,
        "feature": tc.feature,
        "title": tc.title,
        "description": tc.description,
        "input_data": _parse_request_example(api_spec.request_example) if api_spec else None,
        "expected_status": api_spec.expected_status if api_spec else None,
        "test_steps": tc.test_steps,
        "expected_result": tc.expected_result,
        "review_status": tc.review_status,
        "created_at": tc.created_at,
        "updated_at": tc.updated_at,
        "api_endpoint": api_spec.endpoint if api_spec else None,
        "method": api_spec.method if api_spec else None,
        "request_headers": api_spec.headers if api_spec else None,
    }


@router.get("/testcases/{testcase_id}")
def get_testcase_detail(testcase_id: str, session_id: UUID, db: Session = Depends(get_db)) -> dict:
    ensure_session_exists(db, session_id)

    row = (
        db.query(TestCaseORM, ScenarioORM, ApiSpecORM)
        .join(ScenarioORM, ScenarioORM.scenario_id == TestCaseORM.scenario_id)
        .outerjoin(ApiSpecORM, ApiSpecORM.api_id == ScenarioORM.api_id)
        .filter(
            TestCaseORM.session_id == session_id,
            TestCaseORM.testcase_id == testcase_id,
            ScenarioORM.session_id == session_id,
        )
        .first()
    )

    if row is None:
        raise HTTPException(status_code=404, detail="Testcase not found")

    tc, scenario, api_spec = row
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
        "testcase": _serialize_testcase(tc, requirement_id, api_spec),
        "validation": validation_data,
        "sources": sources,
    }


@router.get("/requirements/{requirement_id}/testcases")
def list_requirement_testcases(requirement_id: str, session_id: UUID, db: Session = Depends(get_db)) -> dict:
    ensure_session_exists(db, session_id)
    rows = (
        db.query(TestCaseORM, ScenarioORM, ApiSpecORM)
        .join(ScenarioORM, ScenarioORM.scenario_id == TestCaseORM.scenario_id)
        .outerjoin(ApiSpecORM, ApiSpecORM.api_id == ScenarioORM.api_id)
        .filter(
            TestCaseORM.session_id == session_id,
            ScenarioORM.session_id == session_id,
            ScenarioORM.requirement_id == requirement_id,
        )
        .order_by(TestCaseORM.created_at.desc())
        .all()
    )

    testcase_ids = [row[0].testcase_id for row in rows]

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
                **_serialize_testcase(row[0], row[1].requirement_id, row[2]),
                "validation": (
                    {
                        "validation_id": validation_map[row[0].testcase_id].validation_id,
                        "score": _to_float(validation_map[row[0].testcase_id].score),
                        "decision": validation_map[row[0].testcase_id].decision,
                    }
                    if row[0].testcase_id in validation_map
                    else None
                ),
            }
            for row in rows
        ],
    }

@router.get("/testcases")
def list_testcases(session_id: UUID, review_status: str | None = None, db: Session = Depends(get_db)) -> dict:
    ensure_session_exists(db, session_id)

    query = (  
        db.query(TestCaseORM, ScenarioORM, ApiSpecORM)
        .join(ScenarioORM, ScenarioORM.scenario_id == TestCaseORM.scenario_id)
        .outerjoin(ApiSpecORM, ApiSpecORM.api_id == ScenarioORM.api_id)
        .filter(
            TestCaseORM.session_id == session_id,
            ScenarioORM.session_id == session_id,
        )
    )

    if review_status is not None:
        query = query.filter(TestCaseORM.review_status == review_status)

    rows = query.order_by(TestCaseORM.created_at.desc()).all()  

    return {
        "session_id": str(session_id),
        "count": len(rows),
        "testcases": [
            _serialize_testcase(
                tc=row[0],
                requirement_id=row[1].requirement_id,
                api_spec=row[2],
            )
            for row in rows
        ],
    }

class ReviewUpdateRequest(BaseModel):
    session_id: UUID
    testcase_ids: List[str]

@router.patch("/testcases/review")
def update_review_status(payload: ReviewUpdateRequest, db: Session = Depends(get_db)):
    ensure_session_exists(db, payload.session_id)

    requested_ids: list[str] = list(dict.fromkeys(payload.testcase_ids))
    if not requested_ids:
        raise HTTPException(status_code=400, detail="testcase_ids must not be empty")

    rows = (
        db.query(TestCaseORM)
        .filter(
            TestCaseORM.session_id == payload.session_id,
            TestCaseORM.testcase_id.in_(requested_ids),
        )
        .all()
    )
    found_ids = {row.testcase_id for row in rows}
    missing_ids = [tc_id for tc_id in requested_ids if tc_id not in found_ids]
    if missing_ids:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Some requested testcase_ids do not exist in current session",
                "missing_ids": missing_ids,
                "requested_count": len(requested_ids),
                "found_count": len(rows),
            },
        )

    for row in rows:
        row.review_status = "approved"

    db.commit()

    return {"message": "updated", "updated_count": len(rows)}


class TestCaseUpdateRequest(BaseModel):
    session_id: UUID
    title: Optional[str] = None
    description: Optional[str] = None
    test_steps: Optional[List[Any]] = None
    expected_result: Optional[List[str]] = None


@router.put("/testcases/{testcase_id}")
def update_testcase(testcase_id: str, payload: TestCaseUpdateRequest, db: Session = Depends(get_db)):
    ensure_session_exists(db, payload.session_id)

    tc = (
        db.query(TestCaseORM)
        .filter(
            TestCaseORM.session_id == payload.session_id,
            TestCaseORM.testcase_id == testcase_id,
        )
        .first()
    )

    if tc is None:
        raise HTTPException(status_code=404, detail="Testcase not found")

    if payload.title is not None:
        tc.title = payload.title
    if payload.description is not None:
        tc.description = payload.description
    if payload.test_steps is not None:
        tc.test_steps = payload.test_steps
    if payload.expected_result is not None:
        tc.expected_result = payload.expected_result
    tc.updated_at = datetime.utcnow()

    db.commit()

    return {"message": "updated", "testcase_id": testcase_id}


@router.delete("/testcases/{testcase_id}")
def delete_testcase(testcase_id: str, session_id: UUID, db: Session = Depends(get_db)):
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

    db.delete(tc)
    db.commit()

    return {"message": "deleted", "testcase_id": testcase_id}
