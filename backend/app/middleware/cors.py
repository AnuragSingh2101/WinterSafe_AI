"""
CORS middleware for FastAPI application.

Uses the configured origins from environment variables.
Applied as a middleware layer to all API routes.
"""

from fastapi.middleware.cors import CORSMiddleware
from ..config import get_cors_origins


def add_cors_middleware(app) -> None:
    """Add CORS middleware to the FastAPI application."""
    origins = get_cors_origins()
    allow_credentials = origins != ["*"]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )