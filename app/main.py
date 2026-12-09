"""FastAPI application entry point for SQL Translator."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import auth, diagnose, explain, levelup, optimize
from app.config import get_settings
from app.core.exceptions import SQLMentorError
from app.models.responses import ErrorResponse, HealthResponse


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="SQL-focused AI mentor, EXPLAIN analyzer, optimizer, and dialect translator.",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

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
    application.include_router(explain.router)
    application.include_router(diagnose.router)
    application.include_router(optimize.router)
    application.include_router(levelup.router)

    return application


app = create_app()
