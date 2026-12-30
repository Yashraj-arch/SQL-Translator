"""FastAPI application entry point for SQL Translator."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import admin, assistant, auth, coach, diagnose, explain, levelup, optimize, translate
from app.config import Settings, get_settings
from app.core.exceptions import SQLMentorError
from app.core.middleware import (
    HTTPSRequiredMiddleware,
    RateLimitMiddleware,
    SecurityHeadersMiddleware,
)
from app.dependencies import get_app_settings
from app.models.responses import ErrorResponse, HealthResponse


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    """Construct and configure the FastAPI application with security middleware."""
    settings = custom_settings or get_settings()
    settings.validate_runtime_security()

    expose_docs = settings.app_env == "development"
    application = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description="SQL-focused AI mentor, dialect translator, and read-only DB assistant.",
        docs_url="/docs" if expose_docs else None,
        redoc_url="/redoc" if expose_docs else None,
        openapi_url="/openapi.json" if expose_docs else None,
    )

    if custom_settings is not None:
        application.dependency_overrides[get_settings] = lambda: custom_settings
        application.dependency_overrides[get_app_settings] = lambda: custom_settings

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    application.add_middleware(SecurityHeadersMiddleware, settings=settings)
    application.add_middleware(HTTPSRequiredMiddleware, settings=settings)
    application.add_middleware(RateLimitMiddleware, settings=settings)

    @application.exception_handler(SQLMentorError)
    async def handle_domain_error(_: Request, exc: SQLMentorError) -> JSONResponse:
        body = ErrorResponse(detail=exc.message, error_type=type(exc).__name__)
        return JSONResponse(status_code=exc.status_code, content=body.model_dump())

    @application.get("/health", response_model=HealthResponse, tags=["system"])
    def health_check() -> HealthResponse:
        return HealthResponse(
            status="ok",
            app_name=settings.app_name,
            environment=settings.app_env,
        )

    application.include_router(auth.router)
    application.include_router(admin.router)
    application.include_router(translate.router)
    application.include_router(coach.router)
    application.include_router(assistant.router)
    application.include_router(explain.router)
    application.include_router(diagnose.router)
    application.include_router(optimize.router)
    application.include_router(levelup.router)

    return application


app = create_app()
