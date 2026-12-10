"""Test ortamı: geçici SQLite veritabanı ve tek seferlik migration."""

import os
import sqlite3
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[1]

_DB_PATH = Path(tempfile.mkdtemp(prefix="openpath-test-")) / "test.db"

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_DB_PATH}"
os.environ["SECRET_KEY"] = "test-secret-key-not-for-production"
os.environ["ACCESS_TOKEN_MINUTES"] = "15"
os.environ["MAX_FAILED_LOGINS"] = "5"
os.environ["LOCKOUT_MINUTES"] = "15"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def _run_alembic(*args: str) -> None:
    result = subprocess.run(  # noqa: S603 — sabit argümanlar, kabuk yok
        [sys.executable, "-m", "alembic", *args],
        cwd=API_ROOT,
        env=os.environ,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr)


_run_alembic("upgrade", "head")


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_database() -> Iterator[None]:
    yield
    if hasattr(app.state, "rate_limiter"):
        app.state.rate_limiter.clear_memory()
    with sqlite3.connect(_DB_PATH) as connection:
        for table in (
            "agent_runs",
            "route_steps",
            "route_requests",
            "barrier_reports",
            "access_status_history",
            "evidence_records",
            "access_features",
            "place_entrances",
            "places",
            "organizations",
            "auth_tokens",
            "refresh_tokens",
            "revoked_access_tokens",
            "audit_logs",
            "user_preferences",
            "access_profiles",
            "users",
        ):
            connection.execute(f"DELETE FROM {table}")
        connection.commit()


@pytest.fixture
def db_path() -> Path:
    return _DB_PATH
