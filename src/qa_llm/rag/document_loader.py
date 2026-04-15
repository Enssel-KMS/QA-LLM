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
        doc = Document(source)
        docs = []

        current_heading = None
        current_texts = []

        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue

            if paragraph.style.name.startswith("Heading"):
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
                    current_texts = []

                current_heading = text

            else:
                current_texts.append(text)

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

