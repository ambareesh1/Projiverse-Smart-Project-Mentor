"""SQL schema intelligence parser."""

from __future__ import annotations

import re

from app.analyzers.code_intelligence.types import DbEntityDetection, FileIntelligence

_CREATE_TABLE = re.compile(
    r"create\s+table\s+(?:if\s+not\s+exists\s+)?[`\"']?(\w+)[`\"']?",
    re.IGNORECASE,
)


class SqlParser:
    language = "sql"

    def supports(self, *, language: str | None, extension: str | None) -> bool:
        return language == "sql" or extension == "sql"

    def parse(self, file_path: str, content: str) -> FileIntelligence:
        result = FileIntelligence(file_path=file_path, language=self.language)
        for table_name in _CREATE_TABLE.findall(content):
            result.db_entities.append(
                DbEntityDetection(
                    name=table_name,
                    entity_type="table",
                    confidence_score=0.9,
                ),
            )
        return result
