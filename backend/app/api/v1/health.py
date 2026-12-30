"""
Health check endpoint for WinterSafe AI backend.

Returns service status and configuration summary.
"""

from fastapi import APIRouter
from ...config import is_development, get_cors_origins

router = APIRouter(tags=["health"])


@router.get("/health", tags=["health"])
async def health_check() -> dict:
    """
    Health check endpoint.

    Returns:
        Service status with environment information.
    """
    return {
        "status": "healthy",
        "service": "WinterSafe AI",
        "version": "0.1.0",
        "environment": "development" if is_development() else "production",
        "cors_origins": get_cors_origins(),
    }