from pydantic import BaseModel
from typing import List
from .scenario import Scenario


class ScenarioList(BaseModel):
    scenarios: List[Scenario]