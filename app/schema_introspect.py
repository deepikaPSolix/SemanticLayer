from __future__ import annotations
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

def introspect_schema(engine: Engine) -> dict:
    insp = inspect(engine)
    out = {
        "engine": engine.dialect.name,
        "version": None,
        "schemas": [],
        "tables": [],
        "columns": [],
        "constraints": [],
        "comments": {}
    }
    try:
        with engine.connect() as conn:
            out["version"] = conn.dialect.server_version_info if hasattr(conn.dialect, 'server_version_info') else None
    except Exception:
        pass

    try:
        schemas = insp.get_schema_names()
    except Exception:
        schemas = [None]
    out["schemas"] = schemas

    for schema in schemas:
        try:
            tables = insp.get_table_names(schema=schema) or []
        except Exception:
            tables = []
        for t in tables:
            out["tables"].append({"schema": schema, "table": t})
            try:
                cols = insp.get_columns(t, schema=schema)
            except Exception:
                cols = []
            for c in cols:
                out["columns"].append({
                    "schema": schema, "table": t, "name": c.get("name"),
                    "type": str(c.get("type")), "nullable": c.get("nullable"), "default": c.get("default")
                })
    return out

def sample_values(engine: Engine, table: str, column: str, schema: str|None=None, n: int=200) -> list:
    ident = f'"{schema}"."{table}"' if schema else f'"{table}"'
    col = f'"{column}"'
    sql = f"SELECT {col} FROM {ident} WHERE {col} IS NOT NULL LIMIT {n}"
    with engine.connect() as conn:
        try:
            rows = conn.exec_driver_sql(sql).fetchmany(n)
            return [r[0] for r in rows]
        except Exception:
            return []

def table_stats(engine: Engine, table: str, schema: str|None=None) -> dict:
    ident = f'"{schema}"."{table}"' if schema else f'"{table}"'
    sql = f"SELECT COUNT(*) FROM {ident}"
    with engine.connect() as conn:
        try:
            cnt = conn.exec_driver_sql(sql).scalar()
        except Exception:
            cnt = None
    return {"row_estimate": cnt}
