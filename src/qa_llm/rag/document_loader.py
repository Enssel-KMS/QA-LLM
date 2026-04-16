from __future__ import annotations

import hashlib
import io
from pathlib import Path
from typing import List

import pandas as pd
from docx import Document
from pypdf import PdfReader

from qa_llm.rag.schemas import LoadedDocument


class DocumentLoader:
    def load(self, file_path: str) -> List[LoadedDocument]:
        path = Path(file_path)
        with open(path, "rb") as f:
            content = f.read()
        return self.load_bytes(content, path.name)

    def load_bytes(self, content: bytes, filename: str) -> List[LoadedDocument]:
        suffix = Path(filename).suffix.lower()
        file_hash = hashlib.sha256(content).hexdigest()
        buf = io.BytesIO(content)

        if suffix == ".pdf":
            docs = self._load_pdf(buf, filename, file_hash)
        elif suffix == ".docx":
            docs = self._load_docx(buf, filename, file_hash)
        elif suffix == ".xlsx":
            docs = self._load_xlsx(buf, filename, file_hash)
        else:
            raise ValueError(f"Unsupported file type: {suffix}")

        return docs

    def _load_pdf(self, source: io.BytesIO, filename: str, file_hash: str) -> List[LoadedDocument]:
        suffix = Path(filename).suffix.lower().lstrip(".")
        reader = PdfReader(source)
        docs: list[LoadedDocument] = []

        for i, page in enumerate(reader.pages, start=1):
            text = page.extract_text()

            if text:
                lines = text.split("\n")
                cleaned_lines = [line.strip() for line in lines if line.strip()]
                text = "\n".join(cleaned_lines)

            if text and text.strip():
                docs.append(
                    LoadedDocument(
                        source_file_name=filename,
                        source_file_path=filename,
                        source_file_type=suffix,
                        file_hash=file_hash,
                        page_no=i,
                        sheet_name=None,
                        heading=None,
                        text=text.strip(),
                    )
                )

        return docs

    def _load_docx(self, source: io.BytesIO, filename: str, file_hash: str) -> List[LoadedDocument]:
        from docx.oxml.ns import qn

        doc = Document(source)
        docs = []

        current_heading = None
        current_texts = []

        def flush():
            if current_texts:
                docs.append(LoadedDocument(
                    source_file_name=filename,
                    source_file_path=filename,
                    source_file_type="docx",
                    file_hash=file_hash,
                    page_no=None,
                    sheet_name=None,
                    heading=current_heading,
                    text="\n".join(current_texts),
                ))
                current_texts.clear()

        # 본문 요소를 문서 순서대로 순회 (단락 + 테이블 모두 포함)
        for block in doc.element.body:
            tag = block.tag.split("}")[-1] if "}" in block.tag else block.tag

            if tag == "p":
                # 단락 처리
                from docx.text.paragraph import Paragraph
                para = Paragraph(block, doc)
                text = para.text.strip()
                if not text:
                    continue

                style_name = para.style.name if para.style else ""
                is_heading = (
                    style_name.startswith("Heading")
                    or style_name.startswith("제목")
                    or style_name.startswith("heading")
                )

                if is_heading:
                    flush()
                    current_heading = text
                else:
                    current_texts.append(text)

            elif tag == "tbl":
                # 테이블 처리: 각 행을 " | " 구분으로 이어붙임
                from docx.table import Table
                table = Table(block, doc)
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells]
                    cells = list(dict.fromkeys(cells))  # 병합 셀 중복 제거
                    row_text = " | ".join(c for c in cells if c)
                    if row_text:
                        current_texts.append(row_text)

        flush()
        return docs

    def _load_xlsx(self, source: io.BytesIO, filename: str, file_hash: str) -> List[LoadedDocument]:
        suffix = Path(filename).suffix.lower().lstrip(".")
        sheets = pd.read_excel(source, sheet_name=None)
        docs: list[LoadedDocument] = []

        for sheet_name, df in sheets.items():
            df = df.fillna("")
            columns = df.columns

            for i, row in enumerate(df.values, start=1):
                row_text = " | ".join(
                    f"{col}: {val}" for col, val in zip(columns, row)
                ).strip()
                if row_text:
                    docs.append(
                        LoadedDocument(
                            source_file_name=filename,
                            source_file_path=filename,
                            source_file_type=suffix,
                            file_hash=file_hash,
                            page_no=None,
                            sheet_name=sheet_name,
                            heading=f"row_{i}",
                            text=row_text,
                        )
                    )

        return docs

