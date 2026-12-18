import json
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from config import Settings
from main import app, settings

PROJECT_ROOT = Path(__file__).resolve().parents[1]
UNREACHABLE_DATABASE_URL = "postgresql://127.0.0.1:1/todo_test"


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def test_root(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello World"}


def test_version(client: TestClient) -> None:
    response = client.get("/version")
    assert response.status_code == 200
    assert app.version == "0.2.0"
    assert response.json() == {"version": app.version, "team": "404"}


@pytest.mark.postgres
def test_health_with_database(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "database": "ok"}


def test_health_without_database(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(settings, "database_url", UNREACHABLE_DATABASE_URL)
    response = client.get("/health", headers={"X-Request-ID": "test-health-503"})
    assert response.status_code == 503
    assert response.json() == {"status": "unhealthy", "database": "unavailable"}
    assert response.headers["X-Request-ID"] == "test-health-503"
    events = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [event["event"] for event in events] == [
        "database unavailable",
        "request finished",
    ]
    assert all(event["request_id"] == "test-health-503" for event in events)


def test_startup_requires_database_url(tmp_path: Path) -> None:
    env = {**os.environ, "PYTHONPATH": str(PROJECT_ROOT), "APP_ENV": "dev"}
    env.pop("DATABASE_URL", None)
    result = subprocess.run(
        [sys.executable, "-c", "import main"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert result.returncode != 0
    assert "ValidationError" in result.stderr
    assert "database_url" in result.stderr
    assert "type=missing" in result.stderr


def test_invalid_app_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "stage")
    with pytest.raises(ValidationError) as error:
        Settings(database_url=UNREACHABLE_DATABASE_URL, _env_file=None)
    assert [(item["loc"], item["type"]) for item in error.value.errors()] == [
        (("app_env",), "literal_error")
    ]


@pytest.mark.parametrize(("app_env", "status_code"), [("dev", 200), ("prod", 404)])
def test_documentation_by_environment(
    tmp_path: Path, app_env: str, status_code: int
) -> None:
    env = {
        **os.environ,
        "APP_ENV": app_env,
        "DATABASE_URL": UNREACHABLE_DATABASE_URL,
        "LOG_LEVEL": "WARNING",
        "PYTHONPATH": str(PROJECT_ROOT),
    }
    script = """
import json
from fastapi.testclient import TestClient
from main import app

with TestClient(app) as client:
    print(json.dumps([client.get(path).status_code for path in ("/docs", "/redoc", "/openapi.json")]))
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [status_code] * 3


def test_database_timeout_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DB_CONNECT_TIMEOUT", raising=False)
    defaults = Settings(database_url=UNREACHABLE_DATABASE_URL, _env_file=None)
    assert defaults.db_connect_timeout == 3
    for timeout in (0, 61):
        with pytest.raises(ValidationError) as error:
            Settings(
                database_url=UNREACHABLE_DATABASE_URL,
                db_connect_timeout=timeout,
                _env_file=None,
            )
        assert error.value.errors()[0]["loc"] == ("db_connect_timeout",)


@pytest.mark.postgres
def test_migrations_applied() -> None:
    with psycopg.connect(
        settings.database_url, connect_timeout=settings.db_connect_timeout
    ) as conn:
        rows = conn.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
        ).fetchall()
    assert {"alembic_version", "tasks"} <= {row[0] for row in rows}
