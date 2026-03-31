from typing import Optional, Dict
from pydantic import BaseModel
from datetime import datetime


class ExportRecord(BaseModel):
    export_id: str

    export_type: str
    file_name: str
    file_path: str

    row_count: int = 0

    exported_by: Optional[str] = None
    export_context: Optional[Dict] = None

    created_at: Optional[datetime] = None