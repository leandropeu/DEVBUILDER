from datetime import datetime

from pydantic import BaseModel, Field


class PythonSandboxRequest(BaseModel):
    project_id: int = Field(ge=1)
    code: str = Field(min_length=1, max_length=20_000)
    timeout_seconds: int | None = Field(default=None, ge=1, le=60)


class SandboxResult(BaseModel):
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False


class SandboxRunItem(BaseModel):
    id: int
    user_id: int
    project_id: int
    language: str
    exit_code: int
    timed_out: bool
    stdout: str
    stderr: str
    created_at: datetime
