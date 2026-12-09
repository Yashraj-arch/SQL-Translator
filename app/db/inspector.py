"""Live schema introspection using SQLAlchemy's Inspector."""

from typing import Any

from sqlalchemy import inspect
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.core.exceptions import DatabaseConnectionError


def fetch_schema_metadata(
    engine: Engine,
    target_tables: list[str] | None = None,
) -> dict[str, Any]:
    """Introspect columns, primary keys, indexes, and foreign keys for target tables."""
    try:
        inspector = inspect(engine)
        available_tables = inspector.get_table_names()
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError(f"Failed to inspect database schema: {exc}") from exc

    available_map = {name.lower(): name for name in available_tables}
    selected_tables: list[str] = []

    if target_tables:
        for table_ref in target_tables:
            # Strip optional schema prefix (e.g., app_db.orders -> orders)
            short_name = table_ref.split(".")[-1].lower()
            if short_name in available_map:
                actual_name = available_map[short_name]
                if actual_name not in selected_tables:
                    selected_tables.append(actual_name)
    else:
        selected_tables = available_tables

    schema_data: dict[str, Any] = {
        "dialect": engine.dialect.name,
        "available_tables": available_tables,
        "tables": {},
    }

    for table_name in selected_tables:
        columns = [
            {
                "name": col["name"],
                "type": str(col["type"]),
                "nullable": bool(col.get("nullable", True)),
                "default": str(col["default"]) if col.get("default") is not None else None,
            }
            for col in inspector.get_columns(table_name)
        ]
        pk_constraint = inspector.get_pk_constraint(table_name) or {}
        indexes = [
            {
                "name": idx.get("name"),
                "columns": idx.get("column_names", []),
                "unique": bool(idx.get("unique", False)),
            }
            for idx in inspector.get_indexes(table_name)
        ]
        foreign_keys = [
            {
                "constrained_columns": fk.get("constrained_columns", []),
                "referred_table": fk.get("referred_table"),
                "referred_columns": fk.get("referred_columns", []),
            }
            for fk in inspector.get_foreign_keys(table_name)
        ]

        schema_data["tables"][table_name] = {
            "columns": columns,
            "primary_key": pk_constraint.get("constrained_columns", []),
            "indexes": indexes,
            "foreign_keys": foreign_keys,
        }

    return schema_data
