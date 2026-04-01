import json
import os
from typing import List

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from pydantic import BaseModel

from qa_llm.core.workflow.qa_graph import stream_generate

from qa_llm.core.repository.testcase_repository import TestCaseRepository
from qa_llm.core.schemas.domain.testcases import TestCase
from qa_llm.core.generator.summary_generator import RequirementSummaryGenerator
from qa_llm.api.routes.health import router as health_router
from qa_llm.api.routes.requirements import router as requirements_router
from qa_llm.api.routes.exports import router as exports_router
from qa_llm.api.routes.testcases import router as testcases_router

from qa_llm.core.generator.chat_generator import ChatGenerator

chat_generator = ChatGenerator()
repository = TestCaseRepository()
summary_generator = RequirementSummaryGenerator()

app = FastAPI(
    title="QA LLM Assistant API",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploaded_docs"
os.makedirs(UPLOAD_DIR, exist_ok=True)

app.include_router(health_router)
app.include_router(requirements_router)
app.include_router(exports_router)
app.include_router(testcases_router)




@app.get("/")
def root():
    return {"message": "QA LLM Assistant API running"}


# =================================================
# 기본적인 CHAT 기능
# =================================================
class ChatRequest(BaseModel):
    message: str

@app.post("/chat")
async def chat(req: ChatRequest):
    answer = await run_in_threadpool(chat_generator.generate, req.message)
    from qa_llm.core.requirement.handler import requirement
    return {
        "answer": answer,
        "requirements": [requirement] if requirement else []
    }

# ------------------------------------------------
# 프론트 requirement 초기화 엔드포인트 추가 
# ------------------------------------------------
@app.post("/requirement/reset")
def reset_requirement():
    from qa_llm.core.requirement.handler import reset
    reset()
    return {"status": "ok"}

# ------------------------------------------------
# Summary 생성 
# ------------------------------------------------

@app.post("/qa/summary")
async def generate_summary(
    requirement: str = Form(...)
):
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
        "summary": summary
    }

# ------------------------------------------------
# TestCase 생성
# ------------------------------------------------
@app.post("/qa/generate")
async def generate_testcases(
    requirement: str = Form(...),
    requirement_id: str = Form(...),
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
    
    try:
        summary = await summary_generator.generate(requirement)
        result = await run_in_threadpool(graph.invoke, {
            "requirement": requirement,
            "requirement_id": requirement_id,
            "summary": summary,
            "files": saved_files
        })
    except (RuntimeError, ValueError) as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"QA generate failed: {e}")

    testcases = result.get("testcases", [])

    return {
        "testcases": [
            tc.model_dump() if hasattr(tc, "model_dump") else tc
            for tc in testcases
        ]
    }



# ------------------------------------------------
# TestCase 스트리밍 생성 (SSE)
# ------------------------------------------------
@app.post("/qa/generate/stream")
async def generate_testcases_stream(
    requirement: str = Form(...),
    requirement_id: str = Form(...),
    files: List[UploadFile] = File(None)
):
    saved_files = []
    if files:
        for file in files:
            file_path = os.path.join(UPLOAD_DIR, file.filename)
            with open(file_path, "wb") as f:
                f.write(await file.read())
            saved_files.append(file_path)

    try:
        summary = await summary_generator.generate(requirement)
    except (RuntimeError, ValueError) as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"QA stream init failed: {e}")

    async def event_gen():
        yield f"data: {json.dumps({'type': 'summary', 'data': {'summary': summary}})}\n\n"
        async for event in stream_generate(requirement, requirement_id, summary, saved_files):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# draft save endpoint
@app.post("/draft/save")
def save_draft(testcase: TestCase):

    repository.save_draft(testcase)

    return {"status": "saved"}
