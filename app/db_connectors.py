from __future__ import annotations
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.engine import Engine
from typing import Dict

class EngineRegistry:
    def __init__(self):
        self._engines: Dict[str, Engine] = {}

    def get_or_create(self, db_id: str, dsn: str) -> Engine:
        if db_id in self._engines:
            return self._engines[db_id]
        engine = create_engine(dsn, future=True)
        self._engines[db_id] = engine
        return engine

    def dispose(self, db_id: str):
        eng = self._engines.pop(db_id, None)
        if eng:
            eng.dispose()

def test_connection(engine: Engine) -> dict:
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}

def engine_dialect_name(engine: Engine) -> str:
    return engine.dialect.name
