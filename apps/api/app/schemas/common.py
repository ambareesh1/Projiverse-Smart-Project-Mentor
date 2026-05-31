"""Shared Pydantic configuration."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class SchemaBase(BaseModel):
    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class TimestampReadMixin(SchemaBase):
    created_at: datetime
    updated_at: datetime


class CreatedAtReadMixin(SchemaBase):
    created_at: datetime


class UUIDReadMixin(SchemaBase):
    id: UUID
