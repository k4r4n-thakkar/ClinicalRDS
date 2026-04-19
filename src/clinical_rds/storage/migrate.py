from __future__ import annotations

from sqlalchemy import inspect, text


def apply_runtime_migrations(engine) -> None:
    """Add columns introduced after first deploy (SQLite / Postgres compatible ADD COLUMN)."""
    insp = inspect(engine)
    if "encounters" not in insp.get_table_names():
        return

    existing = {c["name"] for c in insp.get_columns("encounters")}
    dialect = engine.dialect.name

    # (name, ddl fragment type)
    columns = [
        ("sending_application", "VARCHAR(255)"),
        ("sending_facility", "VARCHAR(255)"),
        ("receiving_application", "VARCHAR(255)"),
        ("receiving_facility", "VARCHAR(255)"),
        ("attending_physician", "TEXT"),
        ("discharge_datetime", "VARCHAR(64)"),
        ("event_recorded_datetime", "VARCHAR(64)"),
        ("raw_payload_sha256", "VARCHAR(64)"),
    ]

    stmts = []
    for name, typ in columns:
        if name not in existing:
            if dialect == "postgresql":
                stmts.append(f'ALTER TABLE encounters ADD COLUMN IF NOT EXISTS "{name}" {typ}')
            else:
                stmts.append(f"ALTER TABLE encounters ADD COLUMN {name} {typ}")

    if not stmts:
        return

    with engine.begin() as conn:
        for stmt in stmts:
            conn.execute(text(stmt))
