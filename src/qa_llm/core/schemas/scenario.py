from pydantic import BaseModel

class Scenario(BaseModel):
    scenario_id: str
    requirement_id: str

    title: str
    description: str
    test_perspective: str