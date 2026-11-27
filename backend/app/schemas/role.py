"""Role schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RoleBase(BaseModel):
    name: str = Field(
        min_length=2,
        max_length=60,
        pattern=r"^[a-z][a-z0-9_-]*$",
        description="شناسه انگلیسی نقش (حروف کوچک، عدد، خط تیره)",
    )
    title: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=300)
    permissions: list[str] = Field(default_factory=list)


class RoleCreate(RoleBase):
    pass


class RoleUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=60,
        pattern=r"^[a-z][a-z0-9_-]*$",
    )
    title: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=300)
    permissions: list[str] | None = None


class RoleRead(RoleBase):
    id: uuid.UUID
    is_system: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PermissionRead(BaseModel):
    code: str
    label: str
