from sqlalchemy.orm import Session

from qa_llm.core.schemas.domain.scenarios import Scenario
from qa_llm.db.models import ScenarioORM


class ScenarioRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert_many(self, scenarios: list[Scenario]) -> None:
        for scenario in scenarios:
            self.upsert(scenario)

    def upsert(self, scenario: Scenario) -> ScenarioORM:
        perspective = self._normalize_test_perspective(scenario.test_perspective)
        row = self.db.get(ScenarioORM, scenario.scenario_id)
        if row is None:
            row = ScenarioORM(
                scenario_id=scenario.scenario_id,
                requirement_id=scenario.requirement_id,
                api_id=scenario.api_id,
                title=scenario.title,
                description=scenario.description,
                test_perspective=perspective,
            )
            self.db.add(row)
            return row

        row.requirement_id = scenario.requirement_id
        row.api_id = scenario.api_id
        row.title = scenario.title
        row.description = scenario.description
        row.test_perspective = perspective
        return row

    def get_requirement_id(self, scenario_id: str) -> str | None:
        row = self.db.get(ScenarioORM, scenario_id)
        if row is None:
            return None
        return row.requirement_id

    @staticmethod
    def _normalize_test_perspective(value: str | None) -> str:
        allowed = {"positive", "negative", "boundary", "state", "exception"}
        if value in allowed:
            return value

        lowered = (value or "").strip().lower()
        mapping = {
            "positive": "positive",
            "negative": "negative",
            "boundary": "boundary",
            "state": "state",
            "exception": "exception",
            "functional": "positive",
        }
        return mapping.get(lowered, "positive")

