from pydantic import BaseModel, Field
from typing import List, Optional, Any

class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    domain: Optional[str] = None

class ProjectOut(ProjectCreate):
    id: int
    class Config: from_attributes = True

class ArtifactIn(BaseModel):
    type: str
    content: str

class TestCaseIn(BaseModel):
    title: str
    steps: List[str]
    expected_result: str = Field(..., alias="expected_result")
    priority: str
    tags: List[str] = []
    requirement_ids: List[str] = []

class TestSuiteIn(BaseModel):
    name: str
    description: Optional[str] = None
    extra_metadata: dict | None = None
    testcases: List[TestCaseIn]

class GenResponse(BaseModel):
    testsuites: List[TestSuiteIn]

# JSON Schema for validation by jsonschema
GEN_JSON_SCHEMA: dict[str, Any] = {
  "type": "object",
  "properties": {
    "testsuites": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "properties": {
          "name": {"type": "string"},
          "description": {"type": ["string", "null"]},
          "extra_metadata": {"type": ["object", "null"]},
          "testcases": {
            "type": "array",
            "minItems": 1,
            "items": {
              "type": "object",
              "properties": {
                "title": {"type": "string"},
                "steps": {"type": "array", "items": {"type": "string"}, "minItems": 1},
                "expected_result": {"type": "string"},
                "priority": {"type": "string", "enum": ["P0", "P1", "P2", "P3"]},
                "tags": {"type": "array", "items": {"type": "string"}},
                "requirement_ids": {"type": "array", "items": {"type": "string"}}
              },
              "required": ["title", "steps", "expected_result", "priority"]
            }
          }
        },
        "required": ["name", "testcases"]
      }
    }
  },
  "required": ["testsuites"]
}
