"""Application-specific exceptions with stable error codes and safe public messages."""

from typing import Any


class AppError(Exception):
    """Base exception for domain and HTTP errors."""

    status_code: int = 500
    code: str = "INTERNAL_ERROR"
    user_message: str = "An unexpected error occurred. Please try again."

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        details: dict[str, Any] | None = None,
        user_message: str | None = None,
        internal_message: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.internal_message = internal_message or message
        if code is not None:
            self.code = code
        if user_message is not None:
            self.user_message = user_message
        self.details = _sanitize_details(details)

    @property
    def public_message(self) -> str:
        return self.user_message


class NotFoundError(AppError):
    status_code = 404
    code = "NOT_FOUND"
    user_message = "The requested resource was not found."


class ProjectNotFoundError(NotFoundError):
    code = "PROJECT_NOT_FOUND"
    user_message = "Project not found."

    def __init__(self, project_id: str | None = None) -> None:
        internal = "Project not found"
        if project_id:
            internal = f"Project not found: {project_id}"
        super().__init__(
            internal,
            code=self.code,
            user_message=self.user_message,
            internal_message=internal,
        )


class UserNotFoundError(NotFoundError):
    code = "USER_NOT_FOUND"
    user_message = "User not found."


class ValidationAppError(AppError):
    status_code = 422
    code = "VALIDATION_ERROR"
    user_message = "The request could not be validated."


class UnauthorizedError(AppError):
    status_code = 401
    code = "UNAUTHORIZED"
    user_message = "Authentication is required for this action."


class ForbiddenError(AppError):
    status_code = 403
    code = "FORBIDDEN"
    user_message = "You do not have permission to perform this action."


class ConflictError(AppError):
    status_code = 409
    code = "CONFLICT"
    user_message = "This action conflicts with the current state."


class UploadValidationError(AppError):
    status_code = 400
    code = "UPLOAD_VALIDATION_ERROR"
    user_message = "The upload could not be accepted. Check the file and try again."


class ZipExtractionError(AppError):
    status_code = 400
    code = "ZIP_EXTRACTION_ERROR"
    user_message = "We could not safely extract the uploaded archive."


class ZipCorruptedError(ZipExtractionError):
    code = "ZIP_CORRUPTED"
    user_message = "The ZIP archive is corrupted or unreadable."


class ZipSlipError(ZipExtractionError):
    code = "ZIP_SLIP_DETECTED"
    user_message = "The ZIP archive contains unsafe paths and was rejected."


class ProjectNotUploadableError(ConflictError):
    code = "PROJECT_NOT_UPLOADABLE"
    user_message = "This project cannot accept uploads in its current state."


class GitImportError(AppError):
    status_code = 502
    code = "GIT_IMPORT_ERROR"
    user_message = "We could not import the repository. Check the URL and try again."


class InvalidGitHubUrlError(AppError):
    status_code = 400
    code = "INVALID_GITHUB_URL"
    user_message = "The GitHub URL is invalid."


class GitHubRepositoryNotFoundError(NotFoundError):
    code = "REPOSITORY_NOT_FOUND"
    user_message = "The GitHub repository was not found or is private."


class GitHubRepositoryTooLargeError(AppError):
    status_code = 413
    code = "REPOSITORY_TOO_LARGE"
    user_message = "The repository is too large to import."


class GitHubImportFailedError(GitImportError):
    code = "IMPORT_FAILED"


class AnalysisError(AppError):
    status_code = 500
    code = "ANALYSIS_ERROR"
    user_message = "Project analysis failed. Please try again later."


class LLMProviderError(AppError):
    status_code = 502
    code = "LLM_PROVIDER_ERROR"
    user_message = "The AI service is temporarily unavailable. Please try again."


class LLMConfigurationError(AppError):
    status_code = 503
    code = "LLM_NOT_CONFIGURED"
    user_message = "AI features are not configured on this server."


class LLMGatewayError(LLMProviderError):
    code = "LLM_GATEWAY_ERROR"


class ExplanationNotFoundError(NotFoundError):
    code = "EXPLANATION_NOT_FOUND"
    user_message = "Explanation section not found."


class VoiceNotConfiguredError(AppError):
    status_code = 503
    code = "VOICE_NOT_CONFIGURED"
    user_message = "Voice features are not configured."


class VoiceProviderError(AppError):
    status_code = 502
    code = "VOICE_PROVIDER_ERROR"
    user_message = "Voice generation failed. Please try again."


class PipelineValidationError(AppError):
    status_code = 400
    code = "PIPELINE_VALIDATION_ERROR"
    user_message = "Processing cannot start until required project data is available."


class ProcessingJobError(AppError):
    status_code = 500
    code = "PROCESSING_JOB_ERROR"
    user_message = "Project processing failed. You can retry when ready."


class ProjectProcessingInProgressError(ConflictError):
    code = "PROJECT_PROCESSING_IN_PROGRESS"
    user_message = "Project processing is already in progress."


_SENSITIVE_KEYS = frozenset(
    {
        "password",
        "secret",
        "token",
        "api_key",
        "authorization",
        "cookie",
        "stack",
        "traceback",
    }
)


def _sanitize_details(details: dict[str, Any] | None) -> dict[str, Any] | None:
    if not details:
        return None
    cleaned: dict[str, Any] = {}
    for key, value in details.items():
        lower = key.lower()
        if any(marker in lower for marker in _SENSITIVE_KEYS):
            continue
        cleaned[key] = value
    return cleaned or None
