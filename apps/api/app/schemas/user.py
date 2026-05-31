"""User Pydantic schemas."""

from pydantic import EmailStr, Field

from app.models.enums import UserRole
from app.schemas.common import SchemaBase, TimestampReadMixin, UUIDReadMixin


class UserCreate(SchemaBase):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    role: UserRole = UserRole.STUDENT


class UserUpdate(SchemaBase):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = None
    role: UserRole | None = None


class UserRead(UUIDReadMixin, TimestampReadMixin):
    name: str
    email: EmailStr
    role: UserRole


class UserList(SchemaBase):
    items: list[UserRead]
    total: int
