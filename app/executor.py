from __future__ import annotations
from sqlalchemy.engine import Engine
import pandas as pd
from time import perf_counter

def execute_sql(engine: Engine, sql: str, limit: int = 10000, timeout_s: int = 60) -> dict:
    # Enforce limit if not present (best-effort naive append)
    sql_norm = sql.strip()
    if " limit " not in sql_norm.lower():
        sql_norm += f" LIMIT {limit}"
    t0 = perf_counter()
    with engine.connect() as conn:
        # Some drivers may accept execution_options for timeouts; left generic here
        result = conn.exec_driver_sql(sql_norm)
        cols = result.keys()
        rows = result.fetchmany(limit)
    elapsed_ms = int((perf_counter() - t0) * 1000)
    df = pd.DataFrame(rows, columns=cols)
    return {
        "columns": list(cols),
        "rows": df.to_dict(orient="records"),
        "row_count": len(df),
        "elapsed_ms": elapsed_ms,
        "sql_effective": sql_norm
    }
