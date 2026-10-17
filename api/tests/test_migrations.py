from __future__ import annotations

import subprocess
import sys
from pathlib import Path

API = Path(__file__).resolve().parent.parent


def test_migrations_match_models(tmp_path):
    env = {"DATABASE_URL": f"sqlite:///{tmp_path / 'm.db'}", "PATH": "/usr/bin:/bin", "SESSION_SECRET": "x"}
    up = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=API, env=env, capture_output=True, text=True)
    assert up.returncode == 0, up.stderr
    check = subprocess.run([sys.executable, "-m", "alembic", "check"], cwd=API, env=env, capture_output=True, text=True)
    assert check.returncode == 0, check.stderr + check.stdout


def test_migrations_on_postgres_live_in_the_cull_schema():
    import pytest
    from sqlalchemy import create_engine, inspect, text
    from conftest import PG_URL
    url = PG_URL
    if not url:
        pytest.skip("set CULL_TEST_POSTGRES_URL to run against Postgres")
    from cull.db import normalize_url
    eng = create_engine(normalize_url(url))
    with eng.begin() as c:
        c.execute(text("DROP SCHEMA IF EXISTS cull CASCADE"))
    env = {"DATABASE_URL": url, "PATH": "/usr/bin:/bin", "SESSION_SECRET": "x"}
    for cmd in (["upgrade", "head"], ["check"]):
        r = subprocess.run([sys.executable, "-m", "alembic", *cmd], cwd=API, env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr + r.stdout
    tables = set(inspect(eng).get_table_names(schema="cull"))
    assert {"alembic_version", "accounts", "inquiries", "fingerprints"} <= tables
    assert "alembic_version" not in inspect(eng).get_table_names(schema="public")
    eng.dispose()
