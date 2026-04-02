from qa_llm.core.schemas.domain.scenarios import Scenario
from qa_llm.core.schemas.domain.testcases import TestCase
from qa_llm.db.repositories.requirement_repository import RequirementRepository
from qa_llm.db.repositories.scenario_repository import ScenarioRepository
from qa_llm.db.repositories.testcase_repository import TestCaseDBRepository
from qa_llm.db.repositories.testcase_source_repository import TestCaseSourceRepository
from qa_llm.db.repositories.testcase_validation_repository import TestCaseValidationRepository
from qa_llm.db.session import SessionLocal


class TestCaseRepository:
    def __init__(self):
        pass

    def save_generation(
        self,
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
                requirement_id=requirement_id,
                description=requirement_description,
                title=None,
            )

            scenario_repo.upsert_many(scenarios)
            testcase_repo.upsert_many(testcases)

            if source_chunk_ids:
                for testcase in testcases:
                    source_repo.replace_sources(testcase.testcase_id, source_chunk_ids)

            if validation_results:
                validation_repo.upsert_many(validation_results)

            db.commit()

        return testcases

    def save_draft(self, testcase: TestCase) -> TestCase:
        with SessionLocal() as db:
            scenario_repo = ScenarioRepository(db)
            testcase_repo = TestCaseDBRepository(db)

            requirement_id = scenario_repo.get_requirement_id(testcase.scenario_id)
            if requirement_id is None:
                raise ValueError(
                    "Scenario does not exist for this testcase. Save scenario first or use generation flow."
                )

            testcase_repo.upsert(testcase)
            db.commit()

        return testcase

    def list_drafts(self, limit: int = 100) -> list[str]:
        from qa_llm.db.models import TestCaseORM

        with SessionLocal() as db:
            rows = (
                db.query(TestCaseORM.testcase_id)
                .order_by(TestCaseORM.created_at.desc())
                .limit(limit)
                .all()
            )

        return [row[0] for row in rows]

    def load_draft(self, tc_id: str) -> TestCase:
        from qa_llm.db.models import TestCaseORM

        with SessionLocal() as db:
            row = db.get(TestCaseORM, tc_id)

        if row is None:
            raise FileNotFoundError(f"Draft not found: {tc_id}")

        return self._to_domain(row)

    def get_many_by_ids(self, testcase_ids: list[str]) -> list[TestCase]:
        from qa_llm.db.models import TestCaseORM

        if not testcase_ids:
            return []

        with SessionLocal() as db:
            rows = (
                db.query(TestCaseORM)
                .filter(TestCaseORM.testcase_id.in_(testcase_ids))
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
