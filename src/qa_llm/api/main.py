from __future__ import annotations

import json
import hashlib
import logging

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
from qa_llm.rag.api_spec_loader import load_api_spec_bytes
from qa_llm.rag.schemas import LoadedDocument
from qa_llm.db.repositories.chunk_repository import ChunkRepository
from qa_llm.db.repositories.api_spec_repository import ApiSpecRepository
from qa_llm.db.repositories.document_repository import DocumentRepository

logger = logging.getLogger("uvicorn.error")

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


def _is_document_deleted(session_id: UUID, document_id: UUID) -> bool:
    with SessionLocal() as db:
        return DocumentRepository(db).is_deleted(session_id, document_id)


def _raise_if_document_deleted(session_id: UUID, document_id: UUID) -> None:
    if _is_document_deleted(session_id, document_id):
        raise RuntimeError("문서가 삭제되어 업로드 처리를 중단했습니다.")


def _cleanup_deleted_document_vectors(session_id: UUID, source_file_path: str) -> None:
    try:
        VectorStore().delete_by_source_file_path(
            source_file_path=source_file_path,
            session_id=str(session_id),
        )
    except Exception as exc:
        logger.warning(
            "삭제된 문서 vector 정리 실패 session_id=%s source_file_path=%s: %s",
            session_id,
            source_file_path,
            exc,
        )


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
    is_rag: bool = Form(True),
):
    _ensure_session_exists(session_id)

    loader = DocumentLoader()
    chunker = Chunker()
    embedder = Embedder()
    store = VectorStore()

    uploaded_document_ids = []
    total_chunk_count = 0

    for file in files:
        content = await file.read()
        filename = file.filename
        suffix = Path(filename).suffix.lower()
        virtual_path = f"uploads/{session_id}/{filename}"
        document_id: UUID | None = None

        try:
            with SessionLocal() as db:
                document_row = DocumentRepository(db).upsert(
                    session_id=session_id,
                    file_name=filename,
                    file_path=virtual_path,
                    file_type=suffix.lstrip("."),
                    file_hash=None,
                    upload_status="processing",
                    ai_enabled=True,
                )
                db.commit()
                document_id = document_row.document_id

            if document_id is None:
                raise ValueError("document_id 생성 실패")

            if suffix in (".json", ".yaml", ".yml"):
                result = load_api_spec_bytes(content, filename, session_id)
                file_chunks = result["chunks"]
                file_api_specs = result["api_specs"]
            else:
                docs = loader.load_bytes(content, filename)
                file_chunks = chunker.split(docs)
                file_api_specs = []

            if not file_chunks:
                with SessionLocal() as db:
                    DocumentRepository(db).update_status(
                        session_id=session_id,
                        document_id=document_id,
                        upload_status="failed",
                    )
                    db.commit()
                continue

            for chunk in file_chunks:
                chunk.document_id = str(document_id)
                chunk.source_file_path = virtual_path

            with SessionLocal() as db:
                chunk_repo = ChunkRepository(db)

                chunk_repo.delete_by_document_id(
                    session_id=session_id,
                    document_id=document_id,
                )

                chunk_repo.upsert_many(
                    session_id=session_id,
                    chunks=file_chunks,
                )

                if file_api_specs:
                    ApiSpecRepository(db).upsert_many(
                        session_id=session_id,
                        api_specs=file_api_specs,
                    )

                db.commit()

            _raise_if_document_deleted(session_id, document_id)

            embedding_results = await run_in_threadpool(
                embedder.encode,
                file_chunks,
                should_cancel=lambda: _is_document_deleted(session_id, document_id),
            )
            embedded_chunks = [r["chunk"] for r in embedding_results]
            vectors = [r["embedding"] for r in embedding_results]

            _raise_if_document_deleted(session_id, document_id)

            await run_in_threadpool(
                store.add,
                embedded_chunks,
                vectors,
                str(session_id),
            )

            _raise_if_document_deleted(session_id, document_id)

            with SessionLocal() as db:
                repo = DocumentRepository(db)
                repo.update_status(
                    session_id=session_id,
                    document_id=document_id,
                    upload_status="ready",
                )
                if not is_rag:
                    repo.soft_delete(
                        session_id=session_id,
                        document_id=document_id,
                    )
                db.commit()

            uploaded_document_ids.append(str(document_id))
            total_chunk_count += len(file_chunks)

        except Exception as e:
            if document_id is not None:
                if _is_document_deleted(session_id, document_id):
                    logger.info(
                        "문서 삭제 감지로 파일 업로드/임베딩 취소 session_id=%s document_id=%s file_name=%s",
                        session_id,
                        document_id,
                        filename,
                    )
                    _cleanup_deleted_document_vectors(session_id, virtual_path)
                    continue

                with SessionLocal() as db:
                    DocumentRepository(db).update_status(
                        session_id=session_id,
                        document_id=document_id,
                        upload_status="failed",
                    )
                    db.commit()

            raise HTTPException(
                status_code=500,
                detail=f"파일 처리 실패 ({filename}): {e}",
            )

    return {
        "session_id": str(session_id),
        "document_ids": uploaded_document_ids,
        "chunk_count": total_chunk_count,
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
    virtual_path = f"uploads/{session_id}/text_input.txt"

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

    if document_id is None:
        raise HTTPException(status_code=500, detail="문서 ID 생성 실패")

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

    for chunk in chunks:
        chunk.document_id = str(document_id)

    try:
        with SessionLocal() as db:
            chunk_repo = ChunkRepository(db)

            chunk_repo.delete_by_document_id(
                session_id=session_id,
                document_id=document_id,
            )

            chunk_repo.upsert_many(
                session_id=session_id,
                chunks=chunks,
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


    try:
        _raise_if_document_deleted(session_id, document_id)

        embedding_results = await run_in_threadpool(
            Embedder().encode,
            chunks,
            should_cancel=lambda: _is_document_deleted(session_id, document_id),
        )
        vectors = [r["embedding"] for r in embedding_results]

        _raise_if_document_deleted(session_id, document_id)

        await run_in_threadpool(
            VectorStore().add,
            chunks,
            vectors,
            str(session_id),
        )

        _raise_if_document_deleted(session_id, document_id)
    except Exception as e:
        with SessionLocal() as db:
            is_deleted = DocumentRepository(db).is_deleted(session_id, document_id)
            if not is_deleted:
                DocumentRepository(db).update_status(
                    session_id=session_id,
                    document_id=document_id,
                    upload_status="failed",
                )
                db.commit()
            else:
                logger.info(
                    "문서 삭제 감지로 텍스트 임베딩 취소 session_id=%s document_id=%s",
                    session_id,
                    document_id,
                )
                _cleanup_deleted_document_vectors(session_id, virtual_path)
                return {
                    "session_id": str(session_id),
                    "chunk_count": 0,
                    "status": "cancelled",
                }

        raise HTTPException(status_code=500, detail=f"임베딩/벡터 저장 실패: {e}")

    if _is_document_deleted(session_id, document_id):
        logger.info(
            "문서 삭제 감지로 텍스트 벡터 저장 후 정리 session_id=%s document_id=%s",
            session_id,
            document_id,
        )
        _cleanup_deleted_document_vectors(session_id, virtual_path)
        return {
            "session_id": str(session_id),
            "chunk_count": 0,
            "status": "cancelled",
        }

   
    try:
        with SessionLocal() as db:
            DocumentRepository(db).update_status(
                session_id=session_id,
                document_id=document_id,
                upload_status="ready",
            )
            db.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"상태 업데이트 실패: {e}")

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
