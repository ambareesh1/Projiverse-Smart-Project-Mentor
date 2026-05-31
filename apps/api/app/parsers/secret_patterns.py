"""Regex patterns for detecting common secret formats in uploaded code."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

REDACTION_PLACEHOLDER = "[REDACTED_SECRET]"

# (category, compiled pattern) — order matters: longer/more specific patterns first.
SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "private_key",
        re.compile(
            r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"
            r"[\s\S]*?"
            r"-----END (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
        ),
    ),
    (
        "openrouter_api_key",
        re.compile(r"sk-or-v1-[A-Za-z0-9\-_]{20,}"),
    ),
    (
        "openai_api_key",
        re.compile(r"sk-[A-Za-z0-9]{20,}"),
    ),
    (
        "aws_access_key",
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    ),
    (
        "aws_secret_key",
        re.compile(
            r"(?i)(?:aws[_-]?secret[_-]?access[_-]?key|aws_secret_key)"
            r"\s*[:=]\s*['\"]?[A-Za-z0-9/+=]{30,}['\"]?",
        ),
    ),
    (
        "jwt_secret",
        re.compile(
            r"(?i)(?:jwt[_-]?secret|jwt_secret_key)"
            r"\s*[:=]\s*['\"][^'\"]{8,}['\"]",
        ),
    ),
    (
        "jwt_token",
        re.compile(r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"),
    ),
    (
        "database_url",
        re.compile(
            r"(?i)(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)"
            r"(?:\+[a-z0-9]+)?://[^\s'\"]+:[^\s'\"@]+@[^\s'\"]+",
        ),
    ),
    (
        "database_password",
        re.compile(
            r"(?i)(?:db[_-]?password|database[_-]?password|mysql[_-]?password|"
            r"postgres[_-]?password)\s*[:=]\s*['\"][^'\"]{4,}['\"]",
        ),
    ),
    (
        "generic_api_key",
        re.compile(
            r"(?i)(?:api[_-]?key|apikey|x-api-key)"
            r"\s*[:=]\s*['\"][^'\"]{8,}['\"]",
        ),
    ),
    (
        "generic_secret",
        re.compile(
            r"(?i)(?:secret|client[_-]?secret|auth[_-]?token|access[_-]?token)"
            r"\s*[:=]\s*['\"][^'\"]{8,}['\"]",
        ),
    ),
    (
        "generic_password",
        re.compile(
            r"(?i)(?:password|passwd|pwd)"
            r"\s*[:=]\s*['\"][^'\"]{4,}['\"]",
        ),
    ),
)


@dataclass
class SecretFinding:
    category: str
    count: int = 1


@dataclass
class SecretScanResult:
    secrets_detected_count: int = 0
    findings_by_category: dict[str, int] = field(default_factory=dict)
    files_with_secrets: int = 0

    @property
    def has_secrets(self) -> bool:
        return self.secrets_detected_count > 0
