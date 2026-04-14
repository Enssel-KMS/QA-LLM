from typing import Optional
from pydantic import BaseModel
from datetime import datetime


class Chunk(BaseModel):
    chunk_id: str
    document_id: Optional[str] = None

    source_file_name: str
    source_file_path: str
    source_file_type: Optional[str] = None
    file_hash: Optional[str] = None

    chunk_index: int
    page_no: Optional[int] = None
    sheet_name: Optional[str] = None
    heading: Optional[str] = None

    chunk_text: str
    created_at: Optional[datetime] = None
