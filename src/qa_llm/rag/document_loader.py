from __future__ import annotations

import hashlib
from pathlib import Path
from typing import List

import pandas as pd
from docx import Document
from pypdf import PdfReader

from qa_llm.rag.schemas import LoadedDocument


class DocumentLoader:
    def load(self, file_path: str) -> List[LoadedDocument]:
        path = Path(file_path)
        suffix = path.suffix.lower()
        file_hash = self._hash_file(path)

        if suffix == ".pdf":
            docs = self._load_pdf(path, file_hash)
        elif suffix == ".docx":
            docs = self._load_docx(path, file_hash)
        elif suffix == ".xlsx":
            docs = self._load_xlsx(path, file_hash)
        elif suffix == ".txt":
            docs = self._load_txt(path, file_hash)
        else:
            raise ValueError(f"Unsupported file type: {suffix}")

        return docs

    @staticmethod
    def _hash_file(path: Path) -> str:
        digest = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def _load_pdf(self, path: Path, file_hash: str) -> List[LoadedDocument]:
        reader = PdfReader(str(path))
        docs: list[LoadedDocument] = []

        for i, page in enumerate(reader.pages, start=1):
            text = page.extract_text()
            if text and text.strip():
                docs.append(
                    LoadedDocument(
                        source_file_name=path.name,
                        source_file_path=str(path.resolve()),
                        source_file_type=path.suffix.lower().lstrip("."),
                        file_hash=file_hash,
                        page_no=i,
                        sheet_name=None,
                        heading=None,
                        text=text.strip(),
                    )
                )

        return docs

    def _load_docx(self, path: Path, file_hash: str) -> List[LoadedDocument]:
        doc = Document(str(path))
        docs: list[LoadedDocument] = []

        for i, paragraph in enumerate(doc.paragraphs, start=1):
            text = paragraph.text.strip()
            if text:
                docs.append(
                    LoadedDocument(
                        source_file_name=path.name,
                        source_file_path=str(path.resolve()),
                        source_file_type=path.suffix.lower().lstrip("."),
                        file_hash=file_hash,
                        page_no=None,
                        sheet_name=None,
                        heading=f"paragraph_{i}",
                        text=text,
                    )
                )

        return docs

    def _load_xlsx(self, path: Path, file_hash: str) -> List[LoadedDocument]:
        sheets = pd.read_excel(path, sheet_name=None)
        docs: list[LoadedDocument] = []

        for sheet_name, df in sheets.items():
            df = df.fillna("")
            for i, row in enumerate(df.values, start=1):
                row_text = " ".join(str(x) for x in row).strip()
                if row_text:
                    docs.append(
                        LoadedDocument(
                            source_file_name=path.name,
                            source_file_path=str(path.resolve()),
                            source_file_type=path.suffix.lower().lstrip("."),
                            file_hash=file_hash,
                            page_no=None,
                            sheet_name=sheet_name,
                            heading=None,
                            text=row_text,
                        )
                    )

        return docs

    def _load_txt(self, path: Path, file_hash: str) -> List[LoadedDocument]:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read().strip()

        if not text:
            return []

        return [
            LoadedDocument(
                source_file_name=path.name,
                source_file_path=str(path.resolve()),
                source_file_type=path.suffix.lower().lstrip("."),
                file_hash=file_hash,
                page_no=None,
                sheet_name=None,
                heading=None,
                text=text,
            )
        ]
