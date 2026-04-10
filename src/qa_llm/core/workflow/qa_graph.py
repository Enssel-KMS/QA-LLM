from typing import TypedDict, List, Optional
from uuid import UUID

from langgraph.graph import StateGraph, END

from qa_llm.core.generator.scenario_generator import ScenarioGenerator
from qa_llm.core.generator.testcase_generator import TestCaseGenerator
from qa_llm.core.validator.testcase_validator import TestCaseValidator
from qa_llm.core.repository.testcase_repository import TestCaseRepository

from qa_llm.core.schemas.domain.scenarios import Scenario
from qa_llm.core.schemas.domain.testcases import TestCase

# RAG imports
from qa_llm.rag.document_loader import DocumentLoader
from qa_llm.rag.chunker import Chunker
from qa_llm.rag.embedding import Embedder
from qa_llm.rag.vector_store import VectorStore
from qa_llm.rag.retriever import Retriever
from qa_llm.db.repositories.chunk_repository import ChunkRepository
from qa_llm.db.session import SessionLocal


# ==========================================================
# STATE
# ==========================================================

class QAState(TypedDict):

    session_id: str

    requirement: str
    requirement_id: str
    summary: str

    files: Optional[List[str]]

    retrieved_docs: Optional[List[dict]]
    source_chunk_ids: Optional[List[str]]

    scenarios: List[Scenario]

    testcases: List[TestCase]

    validation_result: bool
    validation_results: Optional[List[dict]]
    retry_count: int

    chunks: Optional[List]


# ==========================================================
# COMPONENT INITIALIZATION
# ==========================================================

scenario_generator = ScenarioGenerator()
testcase_generator = TestCaseGenerator()
validator = TestCaseValidator()
repository = TestCaseRepository()

loader = DocumentLoader()
chunker = Chunker()
embedder = Embedder()
store = VectorStore()

retriever = Retriever(store, embedder)
MAX_VALIDATION_RETRIES = 3


# ==========================================================
# RAG NODE
# ==========================================================

def rag_node(state: QAState):
    print("===== RAG NODE START =====")
    print("state keys:", list(state.keys()))
    print("files:", state.get("files"))

    files = state.get("files")

    if not files:
        return {}

    session_id = state["session_id"]
    session_uuid = UUID(session_id)

    docs = []

    for file in files:
        docs.extend(loader.load(file))

    chunks = chunker.split(docs)

    embedding_results = embedder.encode(chunks)
    vectors = [r["embedding"] for r in embedding_results]  

    store.add(chunks, vectors, session_id=session_id)


    chunks_for_bm25 = [
        {"id": c.chunk_id, "text": c.chunk_text, "metadata": {}}
        for c in chunks
    ]
    retriever.build_bm25(chunks_for_bm25)

    retrieved_docs = retriever.search(
        state["requirement"],
        session_id=session_id
    )

    source_chunk_ids = [r["id"] for r in retrieved_docs] if retrieved_docs else []

    source_chunk_ids = [
        str(item).split(":", 1)[1] if ":" in str(item) else str(item)
        for item in source_chunk_ids
    ]


    return {
        "retrieved_docs": retrieved_docs,
        "source_chunk_ids": source_chunk_ids,
        "chunks": chunks,
    }


# ==========================================================
# SCENARIO NODE
# ==========================================================

def scenario_node(state: QAState):

    input_requirement = state.get("summary") or state["requirement"]

    retrieved_docs = state.get("retrieved_docs")

    if retrieved_docs:
        context = "\n\n".join([r["text"] for r in retrieved_docs])
        scenarios = scenario_generator.generate_with_rag(
            input_requirement,
            state["requirement_id"],
            context
        )
    else:
        scenarios = scenario_generator.generate(
            input_requirement,
            state["requirement_id"]
        )

    return {"scenarios": scenarios}


# ==========================================================
# TESTCASE NODE
# ==========================================================

def testcase_node(state: QAState):

    scenarios = state.get("scenarios")

    if not scenarios:
        raise ValueError("No scenarios found in state")

    input_requirement = state.get("summary") or state["requirement"]

    testcases = []

    for scenario in scenarios:

        testcase = testcase_generator.generate(
            input_requirement,
            scenario
        )

        testcases.append(testcase)

    return {
        "testcases": testcases
    }


# ==========================================================
# VALIDATOR NODE
# ==========================================================

def validator_node(state: QAState):

    testcases = state.get("testcases", [])

    if not testcases:
        raise ValueError("No testcases found in state")

    all_valid = True
    validation_results: list[dict] = []

    for tc in testcases:
        result = validator.validate(tc)
        validation_results.append(
            {
                "testcase_id": tc.testcase_id,
                "expected_result_testable": result.get("expected_result_testable", False),
                "steps_executable": result.get("steps_executable", False),
                "input_valid": result.get("input_valid", False),
                "status_valid": result.get("status_valid", False),
                "score": result.get("score"),
                "decision": result.get("decision", "FAIL"),
                "issues": result.get("issues"),
            }
        )
        if not result["valid"]:
            all_valid = False

    current_retry = state.get("retry_count", 0)

    return {
        "validation_result": all_valid,
        "validation_results": validation_results,
        "retry_count": current_retry if all_valid else current_retry + 1,
    }


# ==========================================================
# SAVE NODE
# ==========================================================

def save_node(state: QAState):

    testcases = state.get("testcases", [])

    if not testcases:
        raise ValueError("No testcases found in state")
    
    chunks = state.get("chunks", [])
    
    if chunks:
        with SessionLocal() as db:
            chunk_repo = ChunkRepository(db)
            chunk_repo.upsert_many(
                session_id=UUID(state["session_id"]),
                chunks=chunks
            )
            db.commit()


    repository.save_generation(
        session_id=UUID(state["session_id"]),
        requirement_id=state["requirement_id"],
        requirement_description=state["requirement"],
        scenarios=state.get("scenarios", []),
        testcases=testcases,
        source_chunk_ids=state.get("source_chunk_ids", []),
        validation_results=state.get("validation_results", []),
    )

    return state


def fail_node(state: QAState):
    raise ValueError(f"Validation failed after {MAX_VALIDATION_RETRIES} retries")


# ==========================================================
# GRAPH BUILD
# ==========================================================

builder = StateGraph(QAState)

builder.add_node("rag", rag_node)
builder.add_node("scenario", scenario_node)
builder.add_node("testcase", testcase_node)
builder.add_node("validator", validator_node)
builder.add_node("save", save_node)
builder.add_node("fail", fail_node)


builder.set_entry_point("rag")

builder.add_edge("rag", "scenario")
builder.add_edge("scenario", "testcase")
builder.add_edge("testcase", "validator")

builder.add_conditional_edges(
    "validator",
    lambda state: "save" if state["validation_result"] else ("testcase" if state.get("retry_count", 0) < MAX_VALIDATION_RETRIES else "fail")
)

builder.add_edge("save", END)
builder.add_edge("fail", END)


graph = builder.compile()


# ==========================================================
# STREAMING GENERATOR
# ==========================================================

async def stream_generate(session_id: str, requirement: str, requirement_id: str, summary: str, saved_files: list):
    """Async generator that yields progress events for SSE streaming."""

    state = {
        "session_id": session_id,
        "requirement": requirement,
        "requirement_id": requirement_id,
        "summary": summary,
        "files": saved_files,
        "retrieved_docs": None,
        "source_chunk_ids": [],
        "scenarios": [],
        "testcases": [],
        "validation_result": False,
        "validation_results": [],
        "retry_count": 0,
    }

    try:
        # RAG node
        rag_result = rag_node(state)
        state.update(rag_result)

        # Scenario node
        scenario_result = scenario_node(state)
        state.update(scenario_result)
        scenarios = state.get("scenarios", [])

        scenarios_data = [
            s.model_dump() if hasattr(s, "model_dump") else (s.__dict__ if hasattr(s, "__dict__") else s)
            for s in scenarios
        ]
        yield {"type": "scenarios", "data": {"scenarios": scenarios_data}}

        if not scenarios:
            yield {"type": "error", "data": {"message": "No scenarios generated"}}
            return

        # Testcase node (yield each testcase as it is generated)
        input_requirement = summary or requirement
        testcases = []

        for scenario in scenarios:
            testcase = testcase_generator.generate(input_requirement, scenario)
            testcases.append(testcase)

            tc_data = (
                testcase.model_dump() if hasattr(testcase, "model_dump")
                else (testcase.__dict__ if hasattr(testcase, "__dict__") else testcase)
            )
            yield {"type": "testcase", "data": {"testcase": tc_data}}

        state["testcases"] = testcases

        if not testcases:
            yield {"type": "error", "data": {"message": "No testcases generated"}}
            return

        # Validator node
        validation_results = []
        all_valid = True
        for tc in testcases:
            validation_result = validator.validate(tc)
            validation_results.append(
                {
                    "testcase_id": tc.testcase_id,
                    "expected_result_testable": validation_result.get("expected_result_testable", False),
                    "steps_executable": validation_result.get("steps_executable", False),
                    "input_valid": validation_result.get("input_valid", False),
                    "status_valid": validation_result.get("status_valid", False),
                    "score": validation_result.get("score"),
                    "decision": validation_result.get("decision", "FAIL"),
                    "issues": validation_result.get("issues"),
                }
            )
            if not validation_result.get("valid", False):
                all_valid = False
        state["validation_result"] = all_valid
        state["validation_results"] = validation_results

        # Save node
        if all_valid:
            chunks = state.get("chunks", [])
            if chunks:
                with SessionLocal() as db:
                    chunk_repo = ChunkRepository(db)
                    chunk_repo.upsert_many(
                        session_id=UUID(session_id),
                        chunks=chunks
                    )
                    db.commit()
                    
            repository.save_generation(
                session_id=UUID(session_id),
                requirement_id=requirement_id,
                requirement_description=requirement,
                scenarios=scenarios,
                testcases=testcases,
                source_chunk_ids=state.get("source_chunk_ids", []),
                validation_results=state.get("validation_results", []),
            )

        yield {"type": "done"}

    except Exception as e:
        yield {"type": "error", "data": {"message": str(e)}}
