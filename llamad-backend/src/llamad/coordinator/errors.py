"""Uniform API error exception mapping to OpenAPI ErrorEnvelope."""

from __future__ import annotations

from typing import Any

from llamad.schemas import ErrorDetail, ErrorEnvelope


class ApiError(Exception):
    """Domain/HTTP error rendered as `{ "error": { "code", "message", "details" } }`."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}

    def to_envelope(self) -> ErrorEnvelope:
        return ErrorEnvelope(
            error=ErrorDetail(
                code=self.code,
                message=self.message,
                details=self.details,
            )
        )
