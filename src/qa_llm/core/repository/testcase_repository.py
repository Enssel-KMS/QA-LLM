import json
from pathlib import Path
from typing import List

from qa_llm.core.schemas.testcase import TestCase


class TestCaseRepository:

    def __init__(self, base_dir: str = "project_data/drafts"):

        project_root = Path(__file__).resolve().parents[4]

        self.base_path = project_root / base_dir
        self.base_path.mkdir(parents=True, exist_ok=True)

    def save_draft(self, testcase: TestCase) -> Path:
        """
        TestCase 저장
        """

        tc_id = testcase.testcase_id
        version = 1

        file_path = self._build_file_path(tc_id, version)

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(
                testcase.model_dump(),
                f,
                indent=2,
                ensure_ascii=False
            )

        return file_path

    def list_drafts(self) -> List[str]:

        files = sorted(self.base_path.glob("TC-*_v*.json"))

        return [f.name for f in files]

    def load_draft(self, filename: str) -> TestCase:

        file_path = self.base_path / filename

        if not file_path.exists():
            raise FileNotFoundError(f"Draft not found: {filename}")

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return TestCase(**data)

    def _build_file_path(self, tc_id: str, version: int) -> Path:

        filename = f"{tc_id}_v{version}.json"
        return self.base_path / filename