from __future__ import annotations
import re
from typing import Tuple, List, Dict, Any
import sqlglot

FORBIDDEN = re.compile(r"""\b(INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|TRUNCATE|MERGE|CALL|COPY|ATTACH|FOREIGN\s+DATA\s+WRAPPER|EXTERNAL\s+TABLE|DBLINK|OPENQUERY)\b|;|--""", re.I)

def validate_sql(sql: str) -> Tuple[bool, Dict[str, Any]]:
    info: Dict[str, Any] = {"parsed_ok": False, "forbidden_tokens": [], "errors": []}
    if FORBIDDEN.search(sql or ""):
        info["forbidden_tokens"].append("forbidden_construct")
        return False, info
    try:
        # parse, dialect-agnostic best effort
        sqlglot.parse_one(sql)
        info["parsed_ok"] = True
    except Exception as e:
        info["errors"].append(str(e))
        return False, info
    # Basic cross-db red flags (best-effort): block multiple dot-qualified parts like db.schema.table
    if re.search(r"\w+\.\w+\.\w+", sql):
        info["forbidden_tokens"].append("multi_qualifier")
        return False, info
    return True, info
