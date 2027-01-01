from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator


class StrictInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(StrictInput):
    email: EmailStr
    password: SecretStr = Field(min_length=12, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize(cls, value):
        if not value.isascii():
            raise ValueError("ASCII addresses only")
        return value.lower()

    @field_validator("password")
    @classmethod
    def nonblank(cls, value):
        if not value.get_secret_value().strip():
            raise ValueError("Blank password")
        return value


class Page(StrictInput):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=100000)


class Generate(StrictInput):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    prompt: str = Field(min_length=1, max_length=2000, pattern=r"^[^\x00]+$")


class Submission(Generate):
    request_key: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.-]+$")


class Profile(BaseModel):
    email: str
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class Balance(BaseModel):
    balance: int
    reserved: int
    available: int


class HistoryItem(BaseModel):
    kind: str
    job_id: UUID | None
    balance_delta: int
    reserved_delta: int
    created_at: datetime


class JobView(BaseModel):
    id: UUID
    status: str
    cost: int
    created_at: datetime
    updated_at: datetime
    attempt_count: int
    started_at: datetime | None
    completed_at: datetime | None
    failure: str | None
    result_ref: str | None
