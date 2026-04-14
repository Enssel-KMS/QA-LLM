from dataclasses import dataclass
from typing import Optional


@dataclass
class LoadedDocument:
    source_file_name: str
    source_file_path: str
    source_file_type: Optional[str]
    file_hash: Optional[str]
    page_no: Optional[int]
    sheet_name: Optional[str]
    heading: Optional[str]
    text: str


@dataclass
class Chunk:
    chunk_id: str
    document_id: str | None
    source_file_name: str
    source_file_path: str
    source_file_type: Optional[str]
    file_hash: Optional[str]
    chunk_index: int
    page_no: Optional[int]
    sheet_name: Optional[str]
    heading: Optional[str]
    chunk_text: str
