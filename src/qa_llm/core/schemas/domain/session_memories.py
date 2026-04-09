from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class SessionMemory(BaseModel):
    session_id: str
    summary_text: str
    updated_at: Optional[datetime] = None
