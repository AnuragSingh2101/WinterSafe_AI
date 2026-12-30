"""
Structured error handling and logging middleware for WinterSafe AI.

Provides consistent error responses and structured logging for the API.
"""

import logging
import sys
import traceback
from typing import Any

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException as FastAPIHTTPException

from ..config import is_development

# Configure structured logger
logger = logging.getLogger("wintersafe")
logger.setLevel(logging.INFO)

# Console handler with structured format
handler = logging.StreamHandler(sys.stdout)
handler.setLevel(logging.INFO)

# Format: timestamp | level | component | message
formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S%z",
)
handler.setFormatter(formatter)
logger.addHandler(handler)


class WinterSafeError(Exception):
    """Base exception for WinterSafe AI errors."""

    def __init__(
        self,
        message: str,
        error_code: str,
        status_code: int = 500,
        details: Any = None,
    ):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details
        super().__init__(self.message)


class NotFoundError(WinterSafeError):
    """404 Not Found error."""

    def __init__(self, resource: str, identifier: Any = None):
        msg = f"{resource}"
        if identifier:
            msg += f" with identifier '{identifier}' not found"
        super().__init__(
            message=msg,
            error_code="NOT_FOUND",
            status_code=404,
        )


class ValidationError(WinterSafeError):
    """422 Validation error."""

    def __init__(self, message: str, details: Any = None):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            status_code=422,
            details=details,
        )


class ExternalAPIError(WinterSafeError):
    """502 External API error."""

    def __init__(self, service: str, original_error: str = None):
        super().__init__(
            message=f"Error communicating with {service}",
            error_code="EXTERNAL_API_ERROR",
            status_code=502,
            details=original_error,
        )


class TimeoutError(WinterSafeError):
    """504 Request timeout error."""

    def __init__(self, service: str, timeout_seconds: float):
        super().__init__(
            message=f"Request to {service} timed out after {timeout_seconds}s",
            error_code="REQUEST_TIMEOUT",
            status_code=504,
            details=None,
        )


def format_error_response(error: WinterSafeError) -> dict:
    """Format a WinterSafeError into a consistent JSON error response."""
    response = {
        "error": {
            "code": error.error_code,
            "message": error.message,
        }
    }
    if error.details is not None:
        response["error"]["details"] = error.details
    if is_development():
        response["error"]["traceback"] = traceback.format_exc()
    return response


def log_request(request: Request, message: str = "") -> None:
    """Log an incoming request with structured data."""
    logger.info(
        "%s %s | %s",
        request.method,
        request.url.path,
        message,
        extra={"request_method": request.method, "request_path": request.url.path},
    )


def log_error(error: WinterSafeError, request: Request = None) -> None:
    """Log an error with context."""
    context = ""
    if request:
        context = f" | Path: {request.method} {request.url.path}"
    logger.error(
        "%s%s | Code: %s",
        error.message,
        context,
        error.error_code,
        extra={"error_code": error.error_code},
    )


def setup_error_handlers(app) -> None:
    """Setup all error handlers for the FastAPI application."""

    @app.exception_handler(WinterSafeError)
    async def winter_safe_error_handler(request: Request, exc: WinterSafeError):
        log_error(exc, request)
        return JSONResponse(
            status_code=exc.status_code,
            content=format_error_response(exc),
        )

    @app.exception_handler(FastAPIHTTPException)
    async def fastapi_http_exception_handler(request: Request, exc: FastAPIHTTPException):
        # Convert FastAPI HTTP exceptions to WinterSafeError format
        WinterSafeError(
            message=exc.detail,
            error_code="HTTP_ERROR",
            status_code=exc.status_code,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": "HTTP_ERROR", "message": exc.detail}},
        )

    @app.exception_handler(500)
    async def internal_error_handler(request: Request, exc: Exception):
        log_error(
            WinterSafeError(
                message="Internal server error",
                error_code="INTERNAL_ERROR",
                status_code=500,
                details=str(exc) if is_development() else None,
            ),
            request,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Internal server error",
                }
            },
        )