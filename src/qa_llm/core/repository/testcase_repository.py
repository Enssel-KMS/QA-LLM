from __future__ import annotations

import re
from uuid import UUID

from sqlalchemy.orm import Session

from qa_llm.core.schemas.domain.scenarios import Scenario
from qa_llm.core.schemas.domain.testcases import TestCase
from qa_llm.db.models import ApiSpecORM, ChunkORM, TestCaseORM
from qa_llm.db.repositories.requirement_repository import RequirementRepository
from qa_llm.db.repositories.scenario_repository import ScenarioRepository
from qa_llm.db.repositories.testcase_repository import TestCaseDBRepository
from qa_llm.db.repositories.testcase_source_repository import TestCaseSourceRepository
from qa_llm.db.repositories.testcase_validation_repository import TestCaseValidationRepository
from qa_llm.db.session import SessionLocal

_API_HEADING_RE = re.compile(r"^(GET|POST|PUT|PATCH|DELETE)\s+(/\S+)$")


def _resolve_api_id(
    db: Session,
    session_id: UUID,
    source_chunk_ids: list[str],
    scenarios: list[Scenario], 
) -> int | None:
    """
    API 명세를 시나리오에 연결할 api_id를 찾는다.

    1단계: source_chunk_ids 중 API 헤딩 청크가 있으면 그 endpoint로 ApiSpec 조회
    2단계: source chunk와 같은 문서 내 API 헤딩 청크로 ApiSpec 조회
    불명확하면 연결하지 않고 None 반환
    """
    uuid_ids: list[UUID] = []
    if source_chunk_ids:
        try:
            uuid_ids = [UUID(cid) for cid in source_chunk_ids]
        except (ValueError, AttributeError):
            uuid_ids = []

    # ── 1단계: source_chunk_ids에서 찾기 ────────────────────
    if uuid_ids:
        for chunk in (
            db.query(ChunkORM)
            .filter(
                ChunkORM.id.in_(uuid_ids),
                ChunkORM.session_id == session_id,
                ChunkORM.heading.isnot(None),
            )
            .all()
        ):
            m = _API_HEADING_RE.match(chunk.heading or "")
            if not m:
                continue
            spec = (
                db.query(ApiSpecORM)
                .filter(
                    ApiSpecORM.session_id == session_id,
                    ApiSpecORM.method == m.group(1),
                    ApiSpecORM.endpoint == m.group(2),
                )
                .first()
            )
            if spec:
                return spec.api_id

    # ── 2단계: source chunk와 같은 문서 내 API 헤딩 찾기 ─────
    if uuid_ids:
        doc_ids = {
            row.document_id
            for row in db.query(ChunkORM.document_id)
            .filter(ChunkORM.id.in_(uuid_ids), ChunkORM.session_id == session_id)
            .all()
        }
        for chunk in (
            db.query(ChunkORM)
            .filter(
                ChunkORM.document_id.in_(doc_ids),
                ChunkORM.session_id == session_id,
                ChunkORM.heading.isnot(None),
            )
            .all()
        ):
            m = _API_HEADING_RE.match(chunk.heading or "")
            if not m:
                continue
            spec = (
                db.query(ApiSpecORM)
                .filter(
                    ApiSpecORM.session_id == session_id,
                    ApiSpecORM.method == m.group(1),
                    ApiSpecORM.endpoint == m.group(2),
                )
                .first()
            )
            if spec:
                return spec.api_id

    # ── 3단계: 세션의 모든 API 헤딩 청크와 시나리오 텍스트 기반 매칭 ──
    scenario_text = " ".join(
        f"{s.title} {s.description}" for s in scenarios
    ).lower()

    all_api_chunks = (
        db.query(ChunkORM)
        .filter(
            ChunkORM.session_id == session_id,
            ChunkORM.heading.isnot(None),
        )
        .all()
    )

    best_api_id = None
    best_score = 0
    for chunk in all_api_chunks:
        m = _API_HEADING_RE.match(chunk.heading or "")
        if not m:
            continue
        spec = (
            db.query(ApiSpecORM)
            .filter(
                ApiSpecORM.session_id == session_id,
                ApiSpecORM.method == m.group(1),
                ApiSpecORM.endpoint == m.group(2),
            )
            .first()
        )
        if not spec:
            continue
        # 엔드포인트 경로 세그먼트가 시나리오 텍스트에 몇 개 포함되는지로 점수 계산
        path_parts = [p for p in m.group(2).split("/") if p]
        score = sum(1 for part in path_parts if part.lower() in scenario_text)
        if score > best_score:
            best_score = score
            best_api_id = spec.api_id

    if best_api_id is not None:
        return best_api_id

    # ── 4단계: 세션에 ApiSpec 단 하나면 그대로 사용 ──────────
    api_specs = db.query(ApiSpecORM).filter(ApiSpecORM.session_id == session_id).all()
    if len(api_specs) == 1:
        return api_specs[0].api_id

    return None


class TestCaseRepository:
    def __init__(self):
        pass

    def save_generation(
        self,
        session_id: UUID,
        requirement_id: str,
        requirement_description: str,
        scenarios: list[Scenario],
        testcases: list[TestCase],
        source_chunk_ids: list[str] | None = None,
        validation_results: list[dict] | None = None,
    ) -> list[TestCase]:
        source_chunk_ids = source_chunk_ids or []
        validation_results = validation_results or []

        with SessionLocal() as db:
            req_repo = RequirementRepository(db)
            scenario_repo = ScenarioRepository(db)
            testcase_repo = TestCaseDBRepository(db)
            source_repo = TestCaseSourceRepository(db)
            validation_repo = TestCaseValidationRepository(db)

            req_repo.upsert(
                session_id=session_id,
                requirement_id=requirement_id,
                description=requirement_description,
                title=None,
            )

            # API 명세를 찾을 수 있을 때만 시나리오에 api_id 연결
            api_id = _resolve_api_id(db, session_id, source_chunk_ids, scenarios)
            if api_id is not None:
                for scenario in scenarios:
                    scenario.api_id = api_id

            scenario_repo.upsert_many(session_id=session_id, scenarios=scenarios)
            testcase_repo.upsert_many(session_id=session_id, testcases=testcases)

            if source_chunk_ids:
                for testcase in testcases:
                    source_repo.replace_sources(session_id=session_id, testcase_id=testcase.testcase_id, chunk_ids=source_chunk_ids)

            if validation_results:
                validation_repo.upsert_many(session_id=session_id, validation_results=validation_results)

            db.commit()

        return testcases

    def save_draft(self, session_id: UUID, testcase: TestCase) -> TestCase:
        with SessionLocal() as db:
            scenario_repo = ScenarioRepository(db)
            testcase_repo = TestCaseDBRepository(db)

            requirement_id = scenario_repo.get_requirement_id(session_id=session_id, scenario_id=testcase.scenario_id)
            if requirement_id is None:
                raise ValueError(
                    "Scenario does not exist for this testcase in current session."
                )

            testcase_repo.upsert(session_id=session_id, testcase=testcase)
            db.commit()

        return testcase

    def list_drafts(self, session_id: UUID, limit: int = 100) -> list[str]:
        with SessionLocal() as db:
            rows = (
                db.query(TestCaseORM.testcase_id)
                .filter(TestCaseORM.session_id == session_id)
                .order_by(TestCaseORM.created_at.desc())
                .limit(limit)
                .all()
            )

        return [row[0] for row in rows]

    def load_draft(self, session_id: UUID, tc_id: str) -> TestCase:
        with SessionLocal() as db:
            row = (
                db.query(TestCaseORM)
                .filter(
                    TestCaseORM.session_id == session_id,
                    TestCaseORM.testcase_id == tc_id,
                )
                .first()
            )

        if row is None:
            raise FileNotFoundError(f"Draft not found in current session: {tc_id}")

        return self._to_domain(row)

    def get_many_by_ids(self, session_id: UUID, testcase_ids: list[str]) -> list[TestCase]:
        if not testcase_ids:
            return []

        with SessionLocal() as db:
            rows = (
                db.query(TestCaseORM)
                .filter(
                    TestCaseORM.session_id == session_id,
                    TestCaseORM.testcase_id.in_(testcase_ids),
                )
                .all()
            )

        index = {row.testcase_id: self._to_domain(row) for row in rows}
        ordered: list[TestCase] = []
        for tc_id in testcase_ids:
            tc = index.get(tc_id)
            if tc is not None:
                ordered.append(tc)
        return ordered

    @staticmethod
    def _normalize_expected_result(value) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            result: list[str] = []
            for item in value:
                if isinstance(item, list):
                    result.extend(TestCaseRepository._normalize_expected_result(item))
                else:
                    text = str(item).strip()
                    if text:
                        result.append(text)
            return result

        text = str(value).strip()
        return [text] if text else []

    @staticmethod
    def _to_domain(row) -> TestCase:
        return TestCase(
            testcase_id=row.testcase_id,
            scenario_id=row.scenario_id,
            feature=row.feature,
            title=row.title,
            description=row.description,
            input_data=row.input_data,
            expected_status=row.expected_status,
            test_steps=list(row.test_steps or []),
            expected_result=TestCaseRepository._normalize_expected_result(row.expected_result),
            review_status=row.review_status,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
