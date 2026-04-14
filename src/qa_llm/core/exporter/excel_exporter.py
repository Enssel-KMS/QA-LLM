from pathlib import Path
from typing import List
from datetime import datetime

from openpyxl import Workbook

from qa_llm.core.schemas.domain.testcases import TestCase


class ExcelExporter:

    def __init__(self, export_dir: str = "project_data/exports"):

        project_root = Path(__file__).resolve().parents[4]

        self.export_path = project_root / export_dir

        self.export_path.mkdir(parents=True, exist_ok=True)


    def export_to_excel(self, testcases: List[TestCase]) -> Path:

        wb = Workbook() 
        ws = wb.active
        ws.title = "TestCases"

        headers = [
            "ID",
            "Title",
            "Description",
            "Steps",
            "Expected Result"
        ]

        ws.append(headers)

        for tc in testcases:

            steps_str = "\n".join(tc.test_steps)

            row = [
                tc.testcase_id or "",
                tc.title,
                tc.description,
                steps_str,
                "\n".join(tc.expected_result or [])
            ]

            ws.append(row)


        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

        filename = f"testcases_{timestamp}.xlsx"

        file_path = self.export_path / filename


        wb.save(file_path)


        return file_path
