"""
WinterSafe AI - Main FastAPI Application.

Environmental intelligence platform API.

Connects:
- Open-Meteo Geocoding, Air Quality, and Weather APIs
- Recommendation engine (Clear Air Window scoring)
- AI Assistant (template-based grounded responses)
- CORS and error handling middleware
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import is_development, get_cors_origins
from .logging_config import configure_logging, log_event
from .middleware.cors import add_cors_middleware
from .middleware.error_handler import setup_error_handlers
from .middleware.request_logging import RequestLoggingMiddleware

from .api.v1.health import router as health_router
from .api.v1.air_quality import router as air_quality_router
from .api.v1.weather import router as weather_router
from .api.v1.analysis import router as analysis_router
from .api.v1.recommendations import router as recommendations_router
from .api.v1.assistant import router as assistant_router


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    configure_logging()
    app = FastAPI(
        title="WinterSafe AI",
        version="0.1.0",
        description=(
            "AI-powered winter environmental intelligence platform "
            "for the WeMakeDevs × AWS Winter Hacks 2026 hackathon."
        ),
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    # CORS and request logging middleware
    origins = get_cors_origins()
    add_cors_middleware(app)  # Applies its own origins internally
    app.add_middleware(RequestLoggingMiddleware)

    # Include API routers
    app.include_router(health_router, prefix="/api/v1", tags=["health"])
    app.include_router(air_quality_router, prefix="/api/v1", tags=["air-quality"])
    app.include_router(weather_router, prefix="/api/v1", tags=["weather"])
    app.include_router(analysis_router, prefix="/api/v1", tags=["analysis"])
    app.include_router(recommendations_router, prefix="/api/v1", tags=["recommendations"])
    app.include_router(assistant_router, prefix="/api/v1", tags=["assistant"])

    # Setup error handlers
    setup_error_handlers(app)

    # Root endpoint
    @app.get("/", include_in_schema=False)
    async def root() -> dict:
        """Root endpoint directing to API docs."""
        return {
            "service": "WinterSafe AI",
            "version": "0.1.0",
            "docs": "/api/docs",
            "endpoints": {
                "health": "/api/v1/health",
                "air_quality": "/api/v1/air-quality",
                "weather": "/api/v1/weather",
                "analysis": "/api/v1/analysis",
                "recommendations": "/api/v1/recommendations",
                "assistant": "/api/v1/assistant",
            },
        }

    log_event("app_startup", message="WinterSafe AI FastAPI application initialized")
    return app


# Create app instance for direct running
app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=is_development(),
        reload_dirs=["app"],
    )