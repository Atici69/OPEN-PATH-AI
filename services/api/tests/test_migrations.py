"""Migration testi: boş veritabanında ileri, sonra geri çalışır."""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[1]
TABLES = {"users", "access_profiles", "user_preferences", "audit_logs", "agent_runs"}


def run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "DATABASE_URL": database_url}
    return subprocess.run(  # noqa: S603 — sabit argümanlar, kabuk yok
        [sys.executable, "-m", "alembic", *args],
        cwd=API_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def list_tables(db_path: Path) -> set[str]:
    with sqlite3.connect(db_path) as connection:
        rows = connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return {row[0] for row in rows}


def test_upgrade_then_downgrade(tmp_path: Path) -> None:
    db_path = tmp_path / "migration.db"
    url = f"sqlite+aiosqlite:///{db_path}"

    upgrade = run_alembic(url, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr
    assert TABLES.issubset(list_tables(db_path))

    downgrade = run_alembic(url, "downgrade", "base")
    assert downgrade.returncode == 0, downgrade.stderr
    remaining = list_tables(db_path)
    assert TABLES.isdisjoint(remaining)
    assert "alembic_version" in remaining
