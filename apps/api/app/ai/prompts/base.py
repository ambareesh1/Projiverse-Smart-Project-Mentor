"""Shared prompt template foundation for explanation generation."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PromptTemplate:
    """Reusable prompt definition with system and user sections."""

    name: str
    description: str
    system: str
    user: str

    def format_user(self, **context: str) -> str:
        return self.user.format(**context)

    def build_messages(self, **context: str) -> list[dict[str, str]]:
        return [
            {"role": "system", "content": self.system},
            {"role": "user", "content": self.format_user(**context)},
        ]

    def build_single_prompt(self, **context: str) -> str:
        """Combine system and user into one prompt for simple gateway calls."""
        user_content = self.format_user(**context)
        return f"{self.system.strip()}\n\n{user_content.strip()}"
