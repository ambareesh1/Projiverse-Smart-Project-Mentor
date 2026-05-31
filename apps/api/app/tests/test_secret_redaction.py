"""Tests for secret detection and redaction."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.parsers.secret_patterns import REDACTION_PLACEHOLDER
from app.parsers.secret_redaction import (
    redact_secrets,
    scan_and_redact_file,
    scan_directory,
    scan_text,
)


class TestSecretDetection:
    def test_detects_openai_api_key(self):
        text = 'OPENAI_API_KEY = "sk-abcdefghijklmnopqrstuvwxyz123456"'
        result = scan_text(text)
        assert result.secrets_detected_count >= 1
        assert "openai_api_key" in result.findings_by_category

    def test_detects_openrouter_api_key(self):
        text = "const key = 'sk-or-v1-abc123def456ghi789jkl012'"
        result = scan_text(text)
        assert result.secrets_detected_count >= 1
        assert "openrouter_api_key" in result.findings_by_category

    def test_detects_aws_access_key(self):
        text = "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE"
        result = scan_text(text)
        assert result.secrets_detected_count >= 1
        assert "aws_access_key" in result.findings_by_category

    def test_detects_jwt_token(self):
        token = (
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
            "eyJzdWIiOiIxMjM0NTY3ODkwIn0."
            "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
        )
        result = scan_text(f"token = '{token}'")
        assert result.secrets_detected_count >= 1

    def test_detects_database_url(self):
        text = "DATABASE_URL=postgresql://user:supersecret@localhost:5432/app"
        result = scan_text(text)
        assert result.secrets_detected_count >= 1
        assert "database_url" in result.findings_by_category

    def test_detects_private_key_block(self):
        text = (
            "-----BEGIN RSA PRIVATE KEY-----\n"
            "MIIEpAIBAAKCAQEA7fakekeydata\n"
            "-----END RSA PRIVATE KEY-----"
        )
        result = scan_text(text)
        assert result.secrets_detected_count >= 1
        assert "private_key" in result.findings_by_category

    def test_detects_generic_password_assignment(self):
        text = 'password = "my-super-secret-password"'
        result = scan_text(text)
        assert result.secrets_detected_count >= 1


class TestSecretRedaction:
    def test_redacts_openai_key(self):
        text = 'api_key = "sk-abcdefghijklmnopqrstuvwxyz123456"'
        redacted, count = redact_secrets(text)
        assert count >= 1
        assert "sk-abcdefghijklmnopqrstuvwxyz123456" not in redacted
        assert REDACTION_PLACEHOLDER in redacted

    def test_redacts_database_url(self):
        text = "url = postgres://admin:secretpass@db.internal:5432/main"
        redacted, count = redact_secrets(text)
        assert count >= 1
        assert "secretpass" not in redacted

    def test_redacts_jwt_secret_assignment(self):
        text = 'JWT_SECRET = "my-jwt-signing-secret-value"'
        redacted, count = redact_secrets(text)
        assert count >= 1
        assert "my-jwt-signing-secret-value" not in redacted

    def test_clean_code_unchanged(self):
        text = "def hello():\n    return 'world'\n"
        redacted, count = redact_secrets(text)
        assert count == 0
        assert redacted == text

    def test_redact_does_not_leak_in_scan_result(self):
        secret = "sk-abcdefghijklmnopqrstuvwxyz123456"
        result = scan_text(f"KEY={secret}")
        assert secret not in str(result.findings_by_category)


class TestScanAndRedactFile:
    def test_redacts_secrets_in_place(self, tmp_path: Path):
        file_path = tmp_path / "config.py"
        file_path.write_text(
            'API_KEY = "sk-abcdefghijklmnopqrstuvwxyz123456"\n',
            encoding="utf-8",
        )
        result = scan_and_redact_file(file_path, "config.py")
        assert result.secrets_detected_count >= 1
        stored = file_path.read_text(encoding="utf-8")
        assert "sk-abcdefghijklmnopqrstuvwxyz123456" not in stored
        assert REDACTION_PLACEHOLDER in stored

    def test_scan_directory_redacts_env_file(self, tmp_path: Path):
        env_file = tmp_path / ".env"
        env_file.write_text(
            "OPENROUTER_API_KEY=sk-or-v1-testkey123456789012345678\n",
            encoding="utf-8",
        )
        safe_file = tmp_path / "main.py"
        safe_file.write_text("print('hello')\n", encoding="utf-8")

        result = scan_directory(tmp_path)
        assert result.secrets_detected_count >= 1
        assert "sk-or-v1-testkey123456789012345678" not in env_file.read_text(encoding="utf-8")


class TestDangerousFileExtraction:
    def test_skips_dangerous_executable(self, tmp_path: Path):
        from app.services.code_extraction_service import CodeExtractionService
        import io
        import zipfile

        service = CodeExtractionService(max_file_bytes=1024 * 1024)
        extract_root = tmp_path / "out"
        extract_root.mkdir()

        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("run.bat", "@echo off\n")
            archive.writestr("app.py", "x = 1\n")
        zip_path = tmp_path / "project.zip"
        zip_path.write_bytes(buffer.getvalue())

        result = service.extract(zip_path, extract_root)
        assert result.dangerous_files_count == 1
        assert result.extracted_files_count == 1
        assert (extract_root / "app.py").is_file()
        assert not (extract_root / "run.bat").exists()

    def test_rejects_too_many_files(self, tmp_path: Path):
        from app.core.exceptions import UploadValidationError
        from app.services.code_extraction_service import CodeExtractionService
        import io
        import zipfile

        service = CodeExtractionService(max_file_bytes=1024, max_file_count=2)
        extract_root = tmp_path / "out"
        extract_root.mkdir()

        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            for index in range(5):
                archive.writestr(f"file{index}.txt", "a")
        zip_path = tmp_path / "many.zip"
        zip_path.write_bytes(buffer.getvalue())

        with pytest.raises(UploadValidationError):
            service.extract(zip_path, extract_root)
