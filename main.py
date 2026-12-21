import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app_logging import log, request_context
from config import get_settings

settings = get_settings()

app = FastAPI(
    title="To-Do List API",
    description=(
        "Учебный REST API проекта To-Do List команды 404. "
        "Текущая версия предоставляет служебные эндпоинты "
        "для проверки доступности приложения, состояния базы данных "
        "и получения версии сервиса."
    ),
    version="0.2.0",
    docs_url="/docs" if settings.app_env == "dev" else None,
    redoc_url="/redoc" if settings.app_env == "dev" else None,
    openapi_url="/openapi.json" if settings.app_env == "dev" else None,
)

app.middleware("http")(request_context)

TEAM_NAME = "404"


@app.get(
    "/",
    tags=["Service"],
    summary="Проверка доступности API",
    responses={
        200: {
            "description": "Приложение доступно.",
            "content": {
                "application/json": {
                    "example": {"message": "Hello World"},
                },
            },
        },
    },
)
async def root():
    """Возвращает приветственное сообщение сервиса."""
    return {"message": "Hello World"}


@app.get(
    "/health",
    tags=["Service"],
    summary="Проверка готовности приложения и базы данных",
    responses={
        200: {
            "description": "Приложение и база данных доступны.",
            "content": {
                "application/json": {
                    "example": {
                        "status": "healthy",
                        "database": "ok",
                    },
                },
            },
        },
        503: {
            "description": "База данных недоступна.",
            "content": {
                "application/json": {
                    "example": {
                        "status": "unhealthy",
                        "database": "unavailable",
                    },
                },
            },
        },
    },
)
def health_check():
    """Проверяет готовность API через запрос SELECT 1 к PostgreSQL."""
    database_url = settings.database_url
    try:
        with psycopg.connect(
            database_url,
            connect_timeout=settings.db_connect_timeout,
        ) as conn:
            conn.execute("SELECT 1")
    except psycopg.Error as exc:
        log.warning("database unavailable", error_type=type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "database": "unavailable",
            },
        )

    return {"status": "healthy", "database": "ok"}


@app.get(
    "/version",
    tags=["Service"],
    summary="Получение версии приложения",
    responses={
        200: {
            "description": "Версия приложения и команда-владелец.",
            "content": {
                "application/json": {
                    "example": {
                        "version": app.version,
                        "team": TEAM_NAME,
                    },
                },
            },
        },
    },
)
async def version():
    """Возвращает текущую версию приложения и название команды."""
    return {"version": app.version, "team": TEAM_NAME}
