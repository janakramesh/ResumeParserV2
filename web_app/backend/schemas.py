from typing import Any

from pydantic import BaseModel, Field


class CandidateSaveRequest(BaseModel):
    file_name: str = Field(default="", max_length=255)
    name: str = Field(default="", max_length=255)
    phone_numbers: list[str] = Field(default_factory=list, max_length=20)
    address: str = Field(default="", max_length=1000)
    email: str = Field(default="", max_length=255)
    github: str = Field(default="", max_length=2048)
    linkedin: str = Field(default="", max_length=2048)
    education: str = Field(default="", max_length=10000)
    technical_skills: str = Field(default="", max_length=10000)
    experience: str | list[dict[str, Any]] = Field(default="", max_length=10000)
    work_experience: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    total_experience: float | None = None
    extraction_metadata: dict[str, Any] = Field(default_factory=dict)


class CandidateSaveResponse(BaseModel):
    success: bool
    candidate_id: str
