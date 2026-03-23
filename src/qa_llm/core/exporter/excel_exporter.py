from pathlib import Path
from typing import List
from datetime import datetime

from openpyxl import Workbook

from qa_llm.core.schemas.testcase import TestCase


class ExcelExporter:

    def __init__(self, export_dir: str = "project_data/exports"):

        project_root = Path(__file__).resolve().parents[4]

        self.export_path = project_root / export_dir

        self.export_path.mkdir(parents=True, exist_ok=True)


    def export_to_excel(self, testcases: List[TestCase]) -> Path:

        wb = Workbook() # 새로운 엑셀 파일을 만듦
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

            steps_str = "\n".join(tc.steps)

            row = [
                tc.testcase_id or "",
                tc.title,
                tc.description,
                steps_str,
                tc.expected_result
            ]

            ws.append(row)


        timestamp = datetime.now().strftime("%Y%m%d")

        filename = f"testcases_{timestamp}.xlsx"

        file_path = self.export_path / filename


        wb.save(file_path)


        return file_path