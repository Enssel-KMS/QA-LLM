# 각종 문서를 텍스트로 변환하는 목표를 가진 파일
# 파일을 읽어서 LLM이 사용할 수 있는 텍스트로 바꾼다. 
from pathlib import Path
from typing import List

from pypdf import PdfReader
from docx import Document
import pandas as pd

from qa_llm.rag.schemas import LoadedDocument


class DocumentLoader:

    def load(self, file_path: str) -> List[LoadedDocument]:

        path = Path(file_path)
        suffix = path.suffix.lower() # 파일 확장자를 확인한다

        if suffix == ".pdf":
            docs = self._load_pdf(path)

        elif suffix == ".docx":
            docs = self._load_docx(path)

        elif suffix == ".xlsx":
            docs = self._load_xlsx(path)

        elif suffix == ".txt":
            docs = self._load_txt(path)

        else:
            raise ValueError(f"Unsupported file type: {suffix}")
    
        # ===== DEBUG LOG =====
        print("===== DOCUMENT LOADER =====")
        print("file:", path.name)
        print("doc_count:", len(docs))

        for i, d in enumerate(docs[:3]):
            print("-----")
            print("location:", d.page_or_sheet)
            print("text_length:", len(d.text))
            print("preview:", d.text[:200])

        return docs

    def _load_pdf(self, path: Path) -> List[LoadedDocument]: # 단위: 페이지

        reader = PdfReader(str(path))

        docs = []

        for i, page in enumerate(reader.pages, start=1):

            text = page.extract_text()

            if text and text.strip():

                docs.append(
                    LoadedDocument(
                        source=path.name,
                        page_or_sheet=f"page_{i}",
                        text=text.strip()
                    )
                )

        return docs

    def _load_docx(self, path: Path) -> List[LoadedDocument]: # 단위: 문단 

        doc = Document(str(path))

        docs = []

        for i, p in enumerate(doc.paragraphs, start=1):

            text = p.text.strip()

            if text:

                docs.append(
                    LoadedDocument(
                        source=path.name,
                        page_or_sheet=f"paragraph_{i}",
                        text=text
                    )
                )

        return docs

    def _load_xlsx(self, path: Path) -> List[LoadedDocument]: # 단위: 시트 내 행 

        sheets = pd.read_excel(path, sheet_name=None)

        docs = []

        for sheet_name, df in sheets.items():

            df = df.fillna("")

            for i, row in enumerate(df.values, start=1):

                row_text = " ".join(str(x) for x in row).strip()

                if row_text:

                    docs.append(
                        LoadedDocument(
                            source=path.name,
                            page_or_sheet=f"{sheet_name}_row_{i}",
                            text=row_text
                        )
                    )

        return docs

    def _load_txt(self, path: Path) -> List[LoadedDocument]: # 단위: 전체

        with open(path, "r", encoding="utf-8") as f:

            text = f.read().strip()

        if not text:
            return []

        return [
            LoadedDocument(
                source=path.name,
                page_or_sheet="text",
                text=text
            )
        ]