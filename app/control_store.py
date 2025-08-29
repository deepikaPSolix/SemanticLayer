from __future__ import annotations
from sqlalchemy import create_engine, MetaData, Table, Column, String, Boolean, DateTime, select, insert, update, delete, JSON, text
from sqlalchemy.engine import Engine
from datetime import datetime
from typing import Dict, Any, List

class ControlStore:
    def __init__(self, url: str):
        self.engine: Engine = create_engine(url, future=True)
        self.meta = MetaData()
        self.connections = Table(
            'connections', self.meta,
            Column('db_id', String, primary_key=True),
            Column('dsn', String, nullable=False),
            Column('engine_name', String, nullable=True),
            Column('region', String, nullable=True),
            Column('enabled', Boolean, nullable=False, default=True),
            Column('created_at', DateTime, nullable=False, default=datetime.utcnow),
        )
        self.meta.create_all(self.engine)

    def upsert_connection(self, db_id: str, dsn: str, engine_name: str|None, region: str|None, enabled: bool=True):
        with self.engine.begin() as conn:
            existing = conn.execute(select(self.connections.c.db_id).where(self.connections.c.db_id==db_id)).first()
            if existing:
                conn.execute(update(self.connections).where(self.connections.c.db_id==db_id).values(
                    dsn=dsn, engine_name=engine_name, region=region, enabled=enabled
                ))
            else:
                conn.execute(insert(self.connections).values(
                    db_id=db_id, dsn=dsn, engine_name=engine_name, region=region, enabled=enabled, created_at=datetime.utcnow()
                ))

    def list_connections(self) -> List[Dict[str, Any]]:
        with self.engine.begin() as conn:
            rows = conn.execute(select(self.connections)).mappings().all()
            return [dict(r) for r in rows]

    def get_connection(self, db_id: str) -> Dict[str, Any] | None:
        with self.engine.begin() as conn:
            row = conn.execute(select(self.connections).where(self.connections.c.db_id==db_id)).mappings().first()
            return dict(row) if row else None

    def delete_connection(self, db_id: str):
        with self.engine.begin() as conn:
            conn.execute(delete(self.connections).where(self.connections.c.db_id==db_id))
