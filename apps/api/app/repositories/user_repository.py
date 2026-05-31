"""User repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import UserRole
from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, User)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        return self.db.scalars(stmt).first()

    def list_by_role(self, role: UserRole, *, skip: int = 0, limit: int = 100) -> list[User]:
        stmt = select(User).where(User.role == role).offset(skip).limit(limit)
        return list(self.db.scalars(stmt).all())

    def create_user(self, *, name: str, email: str, role: UserRole = UserRole.STUDENT) -> User:
        user = User(name=name, email=email, role=role)
        return self.create(user)

    def update_user(
        self,
        user: User,
        *,
        name: str | None = None,
        email: str | None = None,
        role: UserRole | None = None,
    ) -> User:
        if name is not None:
            user.name = name
        if email is not None:
            user.email = email
        if role is not None:
            user.role = role
        return self.update(user)
