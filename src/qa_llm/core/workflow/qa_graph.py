import asyncio

from typing import TypedDict, List, Optional
from uuid import UUID

from langgraph.graph import StateGraph, END

from qa_llm.core.generator.scenario_generator import ScenarioGenerator
from qa_llm.core.generator.testcase_generator import TestCaseGenerator
from qa_llm.core.validator.testcase_validator import TestCaseValidator
from qa_llm.core.repository.testcase_repository import TestCaseRepository, _resolve_api_id

from qa_llm.core.schemas.domain.scenarios import Scenario
from qa_llm.core.schemas.domain.testcases import TestCase


from qa_llm.rag.retriever import Retriever

from qa_llm.rag.embedding import Embedder
from qa_llm.rag.vector_store import VectorStore

from qa_llm.db.session import SessionLocal

from qa_llm.db.repositories.chunk_repository import ChunkRepository
from qa_llm.db.models import ChunkORM
from qa_llm.db.models import ApiSpecORM
from qa_llm.db.repositories.requirement_repository import RequirementRepository


def _get_api_spec_data_by_id(db, api_id: int):
    if not api_id:
        return None

    spec = db.query(ApiSpecORM).filter(ApiSpecORM.api_id == api_id).first()
    if not spec:
        return None

    return {
        "endpoint": spec.endpoint,
        "method": spec.method,
        "headers": spec.headers,
        "request_example": spec.request_example,
    }

# ==========================================================
# STATE
# ==========================================================

class QAState(TypedDict):

    session_id: str

    requirement: str
    requirement_id: str
    summary: str


    retrieved_docs: Optional[List[dict]]
    source_chunk_ids: Optional[List[str]]

    scenarios: List[Scenario]

    testcases: List[TestCase]

    validation_result: bool
    validation_results: Optional[List[dict]]
    retry_count: int
    alignment_feedback: Optional[dict]



# ==========================================================
# COMPONENT INITIALIZATION
# ==========================================================

scenario_generator = ScenarioGenerator()
testcase_generator = TestCaseGenerator()
validator = TestCaseValidator()
repository = TestCaseRepository()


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
    print("session_id:", state.get("session_id"))

    session_id = state["session_id"]
    session_uuid = UUID(session_id)

  
    with SessionLocal() as db:
        chunk_repo = ChunkRepository(db)
        chunks = chunk_repo.list_by_session(session_uuid)

    if not chunks:
        return {}

    chunk_pk_map = {
        (str(c.session_id), c.chunk_id.hex): str(c.id)
        for c in chunks
    }

    chunks_for_bm25 = [
        {
            "id": str(c.chunk_id),
            "text": c.chunk_text,
            "metadata": {},
        }
        for c in chunks
    ]
    retriever.build_bm25(chunks_for_bm25)

    retrieved_docs = retriever.search(
        state["requirement"],
        session_id=session_id,
    )

    source_chunk_ids = []
    filtered_docs = []
    if retrieved_docs:
        for item in retrieved_docs:
            raw_id = str(item["id"])

            if ":" in raw_id:
                vs_session_id, logical_chunk_id = raw_id.split(":", 1)
            else:
                vs_session_id, logical_chunk_id = session_id, raw_id
            pk = chunk_pk_map.get((vs_session_id, logical_chunk_id))
            if pk:
                source_chunk_ids.append(pk)
                filtered_docs.append(item)

    return {
        "retrieved_docs": filtered_docs,
        "source_chunk_ids": source_chunk_ids,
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
    feedback_map = state.get("alignment_feedback") or {}

    with SessionLocal() as db:

        for scenario in scenarios:

            api_id = _resolve_api_id(
                    db,
                    UUID(state["session_id"]),
                    state.get("source_chunk_ids", []),
                    [scenario],
                )

            scenario.api_id = api_id

            api_spec_data = _get_api_spec_data_by_id(db, api_id)

            testcase = testcase_generator.generate(
                input_requirement,
                scenario,
                api_spec=api_spec_data,
                num_predict=4096,
                feedback=feedback_map.get(scenario.scenario_id),
            )

            testcases.append(testcase)

    return {"testcases": testcases}

# ==========================================================
# Alignment Feedback Builder
# ==========================================================

def _build_alignment_feedback(
    alignment_issues: list,
) -> str:

    lines = []

    for issue in alignment_issues:

        llm_fb = issue.get("llm_feedback", "")

        if llm_fb:
            lines.append(llm_fb)

        elif issue.get("message"):
            lines.append(
                f"- {issue['message']}"
            )

    return "\n".join(lines)

# ==========================================================
# VALIDATOR NODE
# ==========================================================

def validator_node(state: QAState):

    testcases = state.get("testcases", [])

    if not testcases:
        raise ValueError("No testcases found in state")

    scenarios = state.get("scenarios", [])

    scenario_map = {
        s.scenario_id: s
        for s in scenarios
    }

    all_valid = True

    validation_results: list[dict] = []


    for tc in testcases:
        result = validator.validate(
            tc,
            scenario=scenario_map.get(tc.scenario_id),
        )
        validation_results.append(
            {
                "testcase_id": tc.testcase_id,
                "expected_result_testable": result.get("expected_result_testable", False),
                "steps_executable": result.get("steps_executable", False),
                "input_valid": result.get("input_valid", False),
                "status_valid": result.get("status_valid", False),
                "alignment_valid": result.get("alignment_valid",True,),
                "alignment_issues": result.get("alignment_issues",[],),
                "score": result.get("score"),
                "decision": result.get("decision", "FAIL"),
                "issues": result.get("issues"),
            }
        )
        if not result["valid"]:
            all_valid = False

    current_retry = state.get("retry_count", 0)

    alignment_feedback = {}

    for tc, vr in zip(
        testcases,
        validation_results,
    ):

        if vr.get("alignment_issues"):

            alignment_feedback[tc.scenario_id] = (
                _build_alignment_feedback(
                    vr["alignment_issues"]
                )
            )

    return {
        "validation_result": all_valid,
        "validation_results": validation_results,
        "retry_count": current_retry if all_valid else current_retry + 1,
        "alignment_feedback": alignment_feedback,
    }


# ==========================================================
# SAVE NODE
# ==========================================================

def save_node(state: QAState):

    testcases = state.get("testcases", [])

    if not testcases:
        raise ValueError("No testcases found in state")

    repository.save_generation(
        session_id=UUID(state["session_id"]),
        requirement_id=state["requirement_id"],
        requirement_description=state["requirement"],
        scenarios=state.get("scenarios", []),
        testcases=testcases,
        source_chunk_ids=state.get("source_chunk_ids", []),
        validation_results=state.get("validation_results", []),
    )

    with SessionLocal() as db:
        requirement_repo = RequirementRepository(db)
        requirement_repo.complete_by_id(
            UUID(state["session_id"]),
            state["requirement_id"],
        )
        db.commit()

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

MAX_STREAM_RETRIES = 2


def _generate_validated_testcase(
    input_requirement: str,
    scenario: Scenario,
    api_spec_data: dict | None,
    feedback: str | None = None,
):
    testcase = None
    validation_result = None

    for attempt in range(MAX_STREAM_RETRIES + 1):
        testcase = testcase_generator.generate(
            input_requirement, scenario,
            api_spec=api_spec_data, num_predict=4096,
            feedback=feedback,
        )
        validation_result = validator.validate(testcase, scenario=scenario)

        if validation_result.get("valid", False):
            break

        if validation_result.get("alignment_issues"):
            feedback = _build_alignment_feedback(validation_result["alignment_issues"])

    return testcase, validation_result


async def stream_generate(session_id: str, requirement: str, requirement_id: str, summary: str):
    """Async generator that yields progress events for SSE streaming."""

    state = {
        "session_id": session_id,
        "requirement": requirement,
        "requirement_id": requirement_id,
        "summary": summary,
        "retrieved_docs": None,
        "source_chunk_ids": [],
        "scenarios": [],
        "testcases": [],
        "validation_result": False,
        "validation_results": [],
        "retry_count": 0,
    }

    try:

        rag_result = await asyncio.to_thread(rag_node, state)
        state.update(rag_result)


        scenario_result = await asyncio.to_thread(scenario_node, state)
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


        input_requirement = summary or requirement

        testcases = []
        validation_results = []
        has_warning = False
        feedback_map: dict = {}

        with SessionLocal() as db:

            for scenario in scenarios:
                testcase = None
                validation_result = None

                api_id = _resolve_api_id(
                    db,
                    UUID(session_id),
                    state.get("source_chunk_ids", []),
                    [scenario],
                )

                scenario.api_id = api_id

                print("SCENARIO:", scenario.title, "API_ID:", scenario.api_id)

                api_spec_data = _get_api_spec_data_by_id(db, api_id)

                testcase, validation_result = await asyncio.to_thread(
                    _generate_validated_testcase,
                    input_requirement,
                    scenario,
                    api_spec_data,
                    feedback_map.get(scenario.scenario_id),
                )

                if not validation_result.get("valid", False):
                    has_warning = True

                if validation_result.get("alignment_issues"):
                    feedback_map[scenario.scenario_id] = _build_alignment_feedback(
                        validation_result["alignment_issues"]
                    )

                testcases.append(testcase)

                validation_results.append(
                    {
                        "testcase_id": testcase.testcase_id,
                        "expected_result_testable": validation_result.get("expected_result_testable", False),
                        "steps_executable": validation_result.get("steps_executable", False),
                        "input_valid": validation_result.get("input_valid", False),
                        "status_valid": validation_result.get("status_valid", False),
                        "alignment_valid": validation_result.get("alignment_valid", True),
                        "alignment_issues": validation_result.get("alignment_issues", []),
                        "score": validation_result.get("score"),
                        "decision": validation_result.get("decision", "FAIL"),
                        "issues": validation_result.get("issues"),
                    }
                )

                tc_data = (
                    testcase.model_dump() if hasattr(testcase, "model_dump")
                    else (testcase.__dict__ if hasattr(testcase, "__dict__") else testcase)
                )
                yield {"type": "testcase", "data": {"testcase": tc_data}}

        state["testcases"] = testcases
        state["validation_results"] = validation_results
        state["validation_result"] = not has_warning

        if not testcases:
            yield {"type": "error", "data": {"message": "No testcases generated"}}
            return
        
        await asyncio.to_thread(
            repository.save_generation,
            session_id=UUID(session_id),
            requirement_id=requirement_id,
            requirement_description=requirement,
            scenarios=scenarios,
            testcases=testcases,
            source_chunk_ids=state.get("source_chunk_ids", []),
            validation_results=validation_results,
        )

        with SessionLocal() as db:
            requirement_repo = RequirementRepository(db)
            requirement_repo.complete_by_id(UUID(session_id), requirement_id)
            db.commit()

        yield {
            "type": "done",
            "data": {
                "has_warning": has_warning,
                "message": (
                    "일부 테스트케이스가 검증 기준을 충족하지 못했습니다. 검토 페이지에서 내용을 확인해 주세요."
                    if has_warning
                    else None
                ),
            },
        }

    except Exception as e:
        yield {"type": "error", "data": {"message": str(e)}}

       
