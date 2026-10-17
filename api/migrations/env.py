"""Alembic for Cull. On Postgres everything, including Alembic's own version table, lives in the "cull"
schema, so Cull's migrations never touch the other products sharing the database. On SQLite (local dev
and tests) there are no schemas: the engine translates "cull" away and the version table is plain."""
from __future__ import annotations

from alembic import context
from sqlalchemy import MetaData, text

from cull import models  # noqa: F401 - registers the tables
from cull.db import NAMING, SCHEMA, Base, engine, is_sqlite

VERSION_TABLE = "alembic_version"


def target_metadata(sqlite: bool) -> MetaData:
    if not sqlite:
        return Base.metadata
    md = MetaData(naming_convention=NAMING)
    for t in Base.metadata.sorted_tables:
        t.to_metadata(md, schema=None, referred_schema_fn=lambda *_: None)
    return md


def include_name(name, type_, parent_names):  # noqa: ANN001
    if type_ == "schema":
        return name == SCHEMA
    return True


def run_online() -> None:
    eng = engine()
    sqlite = is_sqlite(str(eng.url))
    with eng.connect() as conn:
        if not sqlite:
            conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{SCHEMA}"'))
            conn.commit()
        context.configure(
            connection=conn,
            target_metadata=target_metadata(sqlite),
            version_table=VERSION_TABLE,
            version_table_schema=None if sqlite else SCHEMA,
            include_schemas=not sqlite,
            include_name=None if sqlite else include_name,
            render_as_batch=sqlite,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Offline mode is not supported; run against a database.")
run_online()
