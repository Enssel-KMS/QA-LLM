# src/qa_llm_assistant/api/main.py

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from typing import List
import os
import json

from pydantic import BaseModel

from qa_llm.core.workflow.qa_graph import graph, stream_generate
from qa_llm.core.repository.testcase_repository import TestCaseRepository
from qa_llm.core.schemas.testcase import TestCase
from qa_llm.core.generator.summary_generator import RequirementSummaryGenerator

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




@app.get("/")
def root():
    return {"message": "QA LLM Assistant API running"}


# =================================================
# 기본적인 CHAT 기능
# =================================================
class ChatRequest(BaseModel):
    message: str

@app.post("/chat")
def chat(req: ChatRequest):
    answer = chat_generator.generate(req.message)
    return {"answer": answer}

# ------------------------------------------------
# Summary 생성 
# ------------------------------------------------

@app.post("/qa/summary")
async def generate_summary(
    requirement: str = Form(...)
):

    summary = summary_generator.generate(requirement)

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

    saved_files = []

    # 파일 저장
    if files:
        for file in files:

            file_path = os.path.join(UPLOAD_DIR, file.filename)

            with open(file_path, "wb") as f:
                f.write(await file.read())

            saved_files.append(file_path)
    
    summary = summary_generator.generate(requirement)

    result = graph.invoke({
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

    summary = summary_generator.generate(requirement)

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