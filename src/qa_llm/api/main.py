# src/qa_llm_assistant/api/main.py

import json
import os
from typing import List

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.concurrency import run_in_threadpool

from qa_llm.core.repository.testcase_repository import TestCaseRepository
from qa_llm.core.schemas.testcase import TestCase
from qa_llm.core.generator.summary_generator import RequirementSummaryGenerator
from qa_llm.api.routes.health import router as health_router
from qa_llm.api.routes.requirements import router as requirements_router


repository = TestCaseRepository()
summary_generator = RequirementSummaryGenerator()

app = FastAPI(
    title="QA LLM Assistant API",
    version="0.1.0"
)

UPLOAD_DIR = "uploaded_docs"
os.makedirs(UPLOAD_DIR, exist_ok=True)

app.include_router(health_router)
app.include_router(requirements_router)


@app.get("/")
def root():
    return {"message": "QA LLM Assistant API running"}

# ------------------------------------------------
# Summary 생성 
# ------------------------------------------------

@app.post("/qa/summary")
async def generate_summary(
    requirement: str = Form(...)
):
    try:
        summary_raw = await summary_generator.generate(requirement, num_predict=128)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    summary = summary_raw
    try:
        parsed = json.loads(summary_raw)
        if isinstance(parsed, dict) and isinstance(parsed.get("summary"), str):
            summary = parsed["summary"].strip()
    except json.JSONDecodeError:
        pass

    return {
        "summary": summary
    }

# ------------------------------------------------
# TestCase 생성
# ------------------------------------------------
@app.post("/qa/generate")
async def generate_testcases(
    requirement: str = Form(...),
    requirement_id: str = Form(...),
    summary: str = Form(...),
    files: List[UploadFile] = File(None)
):
    from qa_llm.core.workflow.qa_graph import graph


    saved_files = []

    # 파일 저장
    if files:
        for file in files:

            file_path = os.path.join(UPLOAD_DIR, file.filename)

            with open(file_path, "wb") as f:
                f.write(await file.read())

            saved_files.append(file_path)

    result = await run_in_threadpool(graph.invoke, {
        "requirement": requirement,
        "requirement_id": requirement_id,
        "summary": summary,
        "files": saved_files
    })

    testcases = result.get("testcases", [])

    return {
        "testcases": [
            tc.model_dump() if hasattr(tc, "model_dump") else tc
            for tc in testcases
        ]
    }



# draft save endpoint
@app.post("/draft/save")
def save_draft(testcase: TestCase):

    repository.save_draft(testcase)

    return {"status": "saved"}
