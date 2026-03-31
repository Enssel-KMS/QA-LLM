from typing import Optional
from pydantic import BaseModel


class APISpec(BaseModel):
    api_id: int
    endpoint: str
    method: str

    headers: Optional[str] = None
    request_example: Optional[str] = None
    expected_status: Optional[int] = None