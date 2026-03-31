from typing import TypedDict, List, Optional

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


# ==========================================================
# STATE
# ==========================================================

class QAState(TypedDict):

    requirement: str
    requirement_id: str
    summary: str

    files: Optional[List[str]]

    retrieved_docs: Optional[dict]

    scenarios: List[Scenario]

    testcases: List[TestCase]

    validation_result: bool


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

    docs = []

    for file in files:
        docs.extend(loader.load(file))

    chunks = chunker.split(docs)

    vectors = embedder.encode(chunks)

    store.add(chunks, vectors)

    retrieved_docs = retriever.search(state["requirement"])

    return {
        "retrieved_docs": retrieved_docs
    }



# ==========================================================
# SCENARIO NODE
# ==========================================================

def scenario_node(state: QAState):

    input_requirement = state.get("summary") or state["requirement"]

    retrieved_docs = state.get("retrieved_docs")

    if retrieved_docs and "documents" in retrieved_docs:

        docs = retrieved_docs["documents"][0]

        context = "\n\n".join(docs)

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

    for tc in testcases:
        result = validator.validate(tc)
        if not result["valid"]:
            all_valid = False
            break

    return {
        "validation_result": all_valid
    }


# ==========================================================
# SAVE NODE
# ==========================================================

def save_node(state: QAState):

    testcases = state.get("testcases", [])

    if not testcases:
        raise ValueError("No testcases found in state")

    for tc in testcases:
        repository.save_draft(tc)

    return state


# ==========================================================
# GRAPH BUILD
# ==========================================================

builder = StateGraph(QAState)

builder.add_node("rag", rag_node)
builder.add_node("scenario", scenario_node)
builder.add_node("testcase", testcase_node)
builder.add_node("validator", validator_node)
builder.add_node("save", save_node)


builder.set_entry_point("rag")

builder.add_edge("rag", "scenario")
builder.add_edge("scenario", "testcase")
builder.add_edge("testcase", "validator")

builder.add_conditional_edges(
    "validator",
    lambda state: "save" if state["validation_result"] else "testcase"
)

builder.add_edge("save", END)


graph = builder.compile()


# ==========================================================
# STREAMING GENERATOR
# ==========================================================

async def stream_generate(requirement: str, requirement_id: str, summary: str, saved_files: list):
    """Async generator that yields progress events for SSE streaming."""

    state = {
        "requirement": requirement,
        "requirement_id": requirement_id,
        "summary": summary,
        "files": saved_files,
        "retrieved_docs": None,
        "scenarios": [],
        "testcases": [],
        "validation_result": False,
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

        # Testcase node — yield each testcase as it's generated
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

        # Validator node
        all_valid = all(validator.validate(tc)["valid"] for tc in testcases)
        state["validation_result"] = all_valid

        # Save node
        if all_valid:
            for tc in testcases:
                repository.save_draft(tc)

        yield {"type": "done"}

    except Exception as e:
        yield {"type": "error", "data": {"message": str(e)}}