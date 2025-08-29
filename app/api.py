from __future__ import annotations
from flask import Flask, request, jsonify, render_template
from . import create_app
from .config import Settings
from .control_store import ControlStore
from .db_connectors import EngineRegistry, test_connection, engine_dialect_name
from .schema_introspect import introspect_schema
from .sql_validator import validate_sql
from .executor import execute_sql
from .merger import align_and_stack
from .llm.planner import HeuristicPlanner, OllamaJSONPlanner
import pandas as pd

app: Flask = create_app()
settings: Settings = app.settings
store = ControlStore(settings.control_db_url)
engines = EngineRegistry()

@app.route('/')
def index():
    return render_template('index.html')

@app.post('/api/connections')
def add_connection():
    data = request.get_json(force=True)
    db_id = (data or {}).get('db_id')
    dsn = (data or {}).get('dsn')
    region = (data or {}).get('region')
    if not db_id or not dsn:
        return jsonify({"ok": False, "error": "db_id and dsn are required"}), 400
    try:
        engine = engines.get_or_create(db_id, dsn)
        probe = test_connection(engine)
        if not probe.get("ok"):
            return jsonify({"ok": False, "error": probe.get("error", "connection failed")}), 400
        engine_name = engine_dialect_name(engine)
        store.upsert_connection(db_id, dsn, engine_name, region, enabled=True)
        return jsonify({"ok": True, "db_id": db_id, "engine": engine_name})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.get('/api/connections')
def list_connections():
    conns = store.list_connections()
    return jsonify({"connections": conns})

def load_catalog():
    catalog_by_db = {}
    for c in store.list_connections():
        if not c.get("enabled"):
            continue
        engine = engines.get_or_create(c["db_id"], c["dsn"])
        meta = introspect_schema(engine)
        catalog_by_db[c["db_id"]] = meta
    return catalog_by_db

def get_planner():
    if settings.ollama_url:
        return OllamaJSONPlanner(settings.ollama_url, settings.ollama_model, default_limit=settings.default_row_limit)
    return HeuristicPlanner(default_limit=settings.default_row_limit)

@app.post('/api/query')
def run_query():
    body = request.get_json(force=True) or {}
    nl_query = (body.get("nl_query") or "").strip()
    if not nl_query:
        return jsonify({"error": "nl_query is required"}), 400

    catalog = load_catalog()
    planner = get_planner()
    plan = planner.plan(nl_query, catalog)

    # Validate and execute per-DB SQL
    per_db_results = {}
    per_db_frames = {}
    for sql_item in plan.get("per_db_sql", []):
        db_id = sql_item.get("db_id")
        sql = sql_item.get("sql")
        if not db_id or not sql:
            continue
        # Validate SQL
        ok, val = validate_sql(sql)
        if not ok:
            per_db_results[db_id] = {"error": "validation_failed", **val, "sql_effective": sql}
            continue
        # Execute
        conn = store.get_connection(db_id)
        if not conn:
            per_db_results[db_id] = {"error": "db_not_found", "sql_effective": sql}
            continue
        engine = engines.get_or_create(db_id, conn["dsn"])
        try:
            res = execute_sql(engine, sql, limit=settings.default_row_limit, timeout_s=settings.default_timeout_s)
            per_db_results[db_id] = res
            # Create DataFrame for possible stacked view
            per_db_frames[db_id] = pd.DataFrame(res["rows"], columns=res["columns"])
        except Exception as e:
            per_db_results[db_id] = {"error": str(e), "sql_effective": sql}

    # Optional stacked view
    stacked_payload = {"enabled": False}
    if settings.enable_stacked_view and per_db_frames:
        ok, reason, combined = align_and_stack(per_db_frames)
        if ok:
            stacked_payload = {
                "enabled": True,
                "columns": combined.columns.tolist(),
                "rows": combined.to_dict(orient="records"),
                "row_count": len(combined)
            }
        else:
            stacked_payload = {"enabled": False, "reason": reason}

    artifacts = {
        "nl_query": plan.get("nl_query"),
        "db_selection": plan.get("db_selection"),
        "combine_mode": plan.get("combine_mode"),
        "policy": {"no_cross_db_sql": True, "no_cross_db_analytics": True, "no_hardcoding": True}
    }

    return jsonify({
        "artifacts": artifacts,
        "results": {
            "per_db": per_db_results,
            "stacked": stacked_payload
        }
    })
