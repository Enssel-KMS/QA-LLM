from __future__ import annotations

import json
import hashlib

from pathlib import Path
from typing import List
from uuid import UUID

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from qa_llm.api.deps import ensure_session_exists
from qa_llm.api.routes.chat import router as chat_router
from qa_llm.api.routes.exports import router as exports_router
from qa_llm.api.routes.health import router as health_router
from qa_llm.api.routes.profiles import router as profiles_router
from qa_llm.api.routes.requirements import router as requirements_router
from qa_llm.api.routes.testcases import router as testcases_router
from qa_llm.api.routes.documents import router as documents_router
from qa_llm.core.generator.summary_generator import RequirementSummaryGenerator
from qa_llm.core.repository.testcase_repository import TestCaseRepository
from qa_llm.core.schemas.domain.testcases import TestCase
from qa_llm.core.workflow.qa_graph import graph, stream_generate
from qa_llm.db.session import SessionLocal

from qa_llm.rag.document_loader import DocumentLoader
from qa_llm.rag.chunker import Chunker
from qa_llm.rag.embedding import Embedder
from qa_llm.rag.vector_store import VectorStore
from qa_llm.rag.api_spec_loader import load_api_spec
from qa_llm.rag.schemas import LoadedDocument
from qa_llm.db.repositories.chunk_repository import ChunkRepository
from qa_llm.db.repositories.api_spec_repository import ApiSpecRepository
from qa_llm.db.repositories.document_repository import DocumentRepository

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

PROJECT_DATA_DIR = Path("project_data")
UPLOAD_ROOT_DIR = PROJECT_DATA_DIR / "uploads"
UPLOAD_ROOT_DIR.mkdir(parents=True, exist_ok=True)

app.include_router(health_router)
app.include_router(profiles_router)
app.include_router(chat_router)
app.include_router(requirements_router)
app.include_router(exports_router)
app.include_router(testcases_router)
app.include_router(documents_router)



def _ensure_session_exists(session_id: UUID) -> None:
    with SessionLocal() as db:
        ensure_session_exists(db, session_id)


@app.get("/")
def root():
    return {"message": "QA LLM Assistant API running"}


@app.post("/requirement/reset")
def reset_requirement(session_id: UUID):
    from qa_llm.core.requirement.handler import reset

    _ensure_session_exists(session_id)
    reset(str(session_id))
    return {"status": "ok", "session_id": str(session_id)}


@app.post("/qa/files/upload")
async def upload_files(
    session_id: UUID = Form(...),
    files: List[UploadFile] = File(...),
):
    _ensure_session_exists(session_id)

    loader = DocumentLoader()
    chunker = Chunker()
    embedder = Embedder()
    store = VectorStore()

    session_upload_dir = UPLOAD_ROOT_DIR / str(session_id) / "original"
    session_upload_dir.mkdir(parents=True, exist_ok=True)

    saved_files = []

    for file in files:
        file_path = session_upload_dir / file.filename

        with open(file_path, "wb") as f:
            f.write(await file.read())

        saved_files.append(str(file_path.resolve()))


    all_chunks = []
    all_api_specs = []
    ready_document_ids: list[UUID] = []

    for path in saved_files:
        suffix = Path(path).suffix.lower()
        document_id: UUID | None = None
        try:
            with SessionLocal() as db:
                document_row = DocumentRepository(db).upsert(
                    session_id=session_id,
                    file_name=Path(path).name,
                    file_path=str(Path(path).resolve()),
                    file_type=suffix.lstrip("."),
                    file_hash=None,
                    upload_status="processing",
                    ai_enabled=True,
                )
                db.commit()
                document_id = document_row.document_id

            if suffix in (".json", ".yaml", ".yml"):
                print(f"[upload] API spec loading: {path}")
                result = load_api_spec(path, session_id)
                file_chunks = result["chunks"]
                all_api_specs.extend(result["api_specs"])
                print(f"[upload] api_specs: {len(result['api_specs'])}, chunks: {len(file_chunks)}")
            else:
                print(f"[upload] loading: {path}")
                docs = loader.load(path)
                print(f"[upload] docs loaded: {len(docs)}")
                file_chunks = chunker.split(docs)
                print(f"[upload] chunks: {len(file_chunks)}")

            if not file_chunks:
                print(f"[upload] 청크 없음, 건너뜀: {path}")
                if document_id is not None:
                    with SessionLocal() as db:
                        DocumentRepository(db).update_status(
                            session_id=session_id,
                            document_id=document_id,
                            upload_status="failed",
                        )
                        db.commit()
                continue

            file_hash = file_chunks[0].file_hash
            if document_id is not None:
                with SessionLocal() as db:
                    DocumentRepository(db).upsert(
                        session_id=session_id,
                        file_name=Path(path).name,
                        file_path=str(Path(path).resolve()),
                        file_type=suffix.lstrip("."),
                        file_hash=file_hash,
                        upload_status="processing",
                        ai_enabled=True,
                    )
                    db.commit()
                for chunk in file_chunks:
                    chunk.document_id = str(document_id)

            embedding_results = embedder.encode(file_chunks)
            vectors = [r["embedding"] for r in embedding_results]
            store.add(file_chunks, vectors, session_id=str(session_id))
            all_chunks.extend(file_chunks)
            if document_id is not None:
                ready_document_ids.append(document_id)
        except Exception as e:
            failed_doc_ids = set(ready_document_ids)
            if document_id is not None:
                failed_doc_ids.add(document_id)
            if failed_doc_ids:
                with SessionLocal() as db:
                    doc_repo = DocumentRepository(db)
                    for failed_id in failed_doc_ids:
                        doc_repo.update_status(
                            session_id=session_id,
                            document_id=failed_id,
                            upload_status="failed",
                        )
                    db.commit()
            print(f"[upload] 처리 실패 {path}: {e}")
            raise HTTPException(status_code=500, detail=f"파일 처리 실패 ({Path(path).name}): {e}")

    try:
        with SessionLocal() as db:
            chunk_repo = ChunkRepository(db)
            for document_id in set(ready_document_ids):
                chunk_repo.delete_by_document_id(session_id=session_id, document_id=document_id)
            chunk_repo.upsert_many(session_id=session_id, chunks=all_chunks)
            if all_api_specs:
                ApiSpecRepository(db).upsert_many(session_id=session_id, api_specs=all_api_specs)
            doc_repo = DocumentRepository(db)
            for document_id in ready_document_ids:
                doc_repo.update_status(
                    session_id=session_id,
                    document_id=document_id,
                    upload_status="ready",
                )
            db.commit()
        print(f"[upload] DB 저장 완료: chunks={len(all_chunks)}, api_specs={len(all_api_specs)}")
    except Exception as e:
        if ready_document_ids:
            with SessionLocal() as db:
                doc_repo = DocumentRepository(db)
                for document_id in ready_document_ids:
                    doc_repo.update_status(
                        session_id=session_id,
                        document_id=document_id,
                        upload_status="failed",
                    )
                db.commit()
        print(f"[upload] DB 저장 실패: {e}")
        raise HTTPException(status_code=500, detail=f"DB 저장 실패: {e}")

    return {
        "session_id": str(session_id),
        "files": saved_files,
        "chunk_count": len(all_chunks)
    }


@app.post("/qa/context/text")
async def upload_text_context(
    session_id: UUID = Form(...),
    text: str = Form(...),
):
    _ensure_session_exists(session_id)

    if not text.strip():
        raise HTTPException(status_code=400, detail="텍스트가 비어 있습니다.")

    text_hash = hashlib.sha256(text.strip().encode("utf-8")).hexdigest()
    virtual_path = str((UPLOAD_ROOT_DIR / str(session_id) / "original" / "text_input.txt").resolve())
    session_upload_dir = UPLOAD_ROOT_DIR / str(session_id) / "original"
    session_upload_dir.mkdir(parents=True, exist_ok=True)
    document_id: UUID | None = None

    try:
        with SessionLocal() as db:
            document_row = DocumentRepository(db).upsert(
                session_id=session_id,
                file_name="text_input.txt",
                file_path=virtual_path,
                file_type="text",
                file_hash=text_hash,
                upload_status="processing",
                ai_enabled=True,
            )
            db.commit()
            document_id = document_row.document_id
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"문서 메타 저장 실패: {e}")

    doc = LoadedDocument(
        source_file_name="text_input",
        source_file_path=virtual_path,
        source_file_type="text",
        file_hash=text_hash,
        page_no=None,
        sheet_name=None,
        heading=None,
        text=text.strip(),
    )

    chunks = Chunker().split([doc])
    if not chunks:
        raise HTTPException(status_code=400, detail="청크 생성 실패: 텍스트를 처리할 수 없습니다.")
    if document_id is None:
        raise HTTPException(status_code=500, detail="문서 ID 생성 실패")
    for chunk in chunks:
        chunk.document_id = str(document_id)

    try:
        with SessionLocal() as db:
            DocumentRepository(db).upsert(
                session_id=session_id,
                file_name="text_input.txt",
                file_path=virtual_path,
                file_type="text",
                file_hash=text_hash,
                upload_status="processing",
                ai_enabled=True,
            )
            db.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"문서 메타 갱신 실패: {e}")

    try:
        embedding_results = Embedder().encode(chunks)
        vectors = [r["embedding"] for r in embedding_results]
        VectorStore().add(chunks, vectors, session_id=str(session_id))
    except Exception as e:
        with SessionLocal() as db:
            DocumentRepository(db).update_status(
                session_id=session_id,
                document_id=document_id,
                upload_status="failed",
            )
            db.commit()
        raise HTTPException(status_code=500, detail=f"임베딩/벡터 저장 실패: {e}")

    try:
        with SessionLocal() as db:
            chunk_repo = ChunkRepository(db)
            chunk_repo.delete_by_document_id(session_id=session_id, document_id=document_id)
            chunk_repo.upsert_many(session_id=session_id, chunks=chunks)
            DocumentRepository(db).update_status(
                session_id=session_id,
                document_id=document_id,
                upload_status="ready",
            )
            db.commit()
    except Exception as e:
        with SessionLocal() as db:
            DocumentRepository(db).update_status(
                session_id=session_id,
                document_id=document_id,
                upload_status="failed",
            )
            db.commit()
        raise HTTPException(status_code=500, detail=f"DB 저장 실패: {e}")

    return {
        "session_id": str(session_id),
        "chunk_count": len(chunks),
    }


@app.post("/qa/summary")
async def generate_summary(
    session_id: UUID = Form(...),
    requirement: str = Form(...),
):
    _ensure_session_exists(session_id)
    try:
        summary_raw = await summary_generator.generate(requirement, num_predict=128)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc))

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
):
    _ensure_session_exists(session_id)

   
    try:
        summary = await summary_generator.generate(requirement)
        result = await run_in_threadpool(
            graph.invoke,
            {
                "session_id": str(session_id),
                "requirement": requirement,
                "requirement_id": requirement_id,
                "summary": summary,
            },
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"QA generate failed: {exc}")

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
):
    _ensure_session_exists(session_id)

    try:
        summary = await summary_generator.generate(requirement)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc))


    async def event_gen():
        yield f"data: {json.dumps({'type': 'summary', 'data': {'summary': summary}})}\n\n"
        async for event in stream_generate(str(session_id), requirement, requirement_id, summary):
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
