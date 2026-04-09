from __future__ import annotations

import json

from pathlib import Path
from typing import List
from uuid import UUID

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from qa_llm.api.deps import ensure_session_exists
from qa_llm.api.routes.exports import router as exports_router
from qa_llm.api.routes.health import router as health_router
from qa_llm.api.routes.profiles import router as profiles_router
from qa_llm.api.routes.requirements import router as requirements_router
from qa_llm.api.routes.testcases import router as testcases_router
from qa_llm.core.generator.chat_generator import ChatGenerator
from qa_llm.core.generator.summary_generator import RequirementSummaryGenerator
from qa_llm.core.repository.testcase_repository import TestCaseRepository
from qa_llm.core.schemas.domain.testcases import TestCase
from qa_llm.core.workflow.qa_graph import graph, stream_generate
from qa_llm.db.session import SessionLocal

chat_generator = ChatGenerator()
repository = TestCaseRepository()
summary_generator = RequirementSummaryGenerator()

app = FastAPI(
    title="QA LLM Assistant API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("uploaded_docs")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app.include_router(health_router)
app.include_router(profiles_router)
app.include_router(requirements_router)
app.include_router(exports_router)
app.include_router(testcases_router)

def _ensure_session_exists(session_id: UUID) -> None:
    with SessionLocal() as db:
        ensure_session_exists(db, session_id)


@app.get("/")
def root():
    return {"message": "QA LLM Assistant API running"}


class ChatRequest(BaseModel):
    message: str
    session_id: UUID


@app.post("/chat")
async def chat(req: ChatRequest):
    _ensure_session_exists(req.session_id)
    result = await run_in_threadpool(chat_generator.generate, req.message, str(req.session_id))
    return {
        "answer": result["answer"],
        "session_id": str(req.session_id),
        "requirements": [result["requirement"]] if result.get("requirement") else [],
    }


@app.post("/requirement/reset")
def reset_requirement(session_id: UUID | None = None):
    from qa_llm.core.requirement.handler import reset

    reset(str(session_id) if session_id else None)
    return {"status": "ok"}


@app.post("/qa/summary")
async def generate_summary(
    session_id: UUID = Form(...),
    requirement: str = Form(...),
):
    _ensure_session_exists(session_id)
    try:
        summary_raw = await summary_generator.generate(requirement, num_predict=128)
    except (RuntimeError, ValueError) as e:
        raise HTTPException(status_code=502, detail=str(e))

    summary = summary_raw
    try:
        parsed = json.loads(summary_raw)
        if isinstance(parsed, dict) and isinstance(parsed.get("summary"), str):
            summary = parsed["summary"].strip()
    except json.JSONDecodeError:
        pass

    return {
        "session_id": str(session_id),
        "summary": summary,
    }


@app.post("/qa/generate")
async def generate_testcases(
    session_id: UUID = Form(...),
    requirement: str = Form(...),
    requirement_id: str = Form(...),
    files: List[UploadFile] = File(None),
):
    _ensure_session_exists(session_id)
    session_upload_dir = UPLOAD_DIR / str(session_id)
    session_upload_dir.mkdir(parents=True, exist_ok=True)

    saved_files: list[str] = []

    if files:
        for file in files:
            file_path = session_upload_dir / file.filename
            with open(file_path, "wb") as f:
                f.write(await file.read())
            saved_files.append(str(file_path.resolve()))

    try:
        summary = await summary_generator.generate(requirement)
        result = await run_in_threadpool(
            graph.invoke,
            {
                "session_id": str(session_id),
                "requirement": requirement,
                "requirement_id": requirement_id,
                "summary": summary,
                "files": saved_files,
            },
        )
    except (RuntimeError, ValueError) as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"QA generate failed: {e}")

    testcases = result.get("testcases", [])

    return {
        "session_id": str(session_id),
        "testcases": [
            tc.model_dump() if hasattr(tc, "model_dump") else tc
            for tc in testcases
        ],
    }


@app.post("/qa/generate/stream")
async def generate_testcases_stream(
    session_id: UUID = Form(...),
    requirement: str = Form(...),
    requirement_id: str = Form(...),
    files: List[UploadFile] = File(None),
):
    _ensure_session_exists(session_id)
    session_upload_dir = UPLOAD_DIR / str(session_id)
    session_upload_dir.mkdir(parents=True, exist_ok=True)

    saved_files = []
    if files:
        for file in files:
            file_path = session_upload_dir / file.filename
            with open(file_path, "wb") as f:
                f.write(await file.read())
            saved_files.append(str(file_path.resolve()))

    try:
        summary = await summary_generator.generate(requirement)
    except (RuntimeError, ValueError) as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"QA stream init failed: {e}")

    async def event_gen():
        yield f"data: {json.dumps({'type': 'summary', 'data': {'summary': summary}})}\n\n"
        async for event in stream_generate(str(session_id), requirement, requirement_id, summary, saved_files):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/draft/save")
def save_draft(
    testcase: TestCase,
    session_id: UUID,
):
    _ensure_session_exists(session_id)
    repository.save_draft(session_id=session_id, testcase=testcase)
    return {"status": "saved", "session_id": str(session_id)}
