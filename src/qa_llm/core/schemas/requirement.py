from pydantic import BaseModel
from typing import Optional


class Requirement(BaseModel):
    requirement_id: str
    title: Optional[str] = None
    description: str