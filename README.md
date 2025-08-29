# Semantic Layer (Multi-DB Fan-out, Zero Federation, Display-only Stacked View, NO Hardcoding)

Local-first Python/Flask scaffold that:
- Registers ANY SQL DB via DSN/URL (no hardcoding).
- Introspects schemas at runtime (dialect-agnostic).
- Plans per-DB queries from an NL prompt (heuristic fallback + optional local LLM via Ollama).
- Generates **one SQL per selected DB** (read-only).
- Validates SQL (forbidden tokens, parse with sqlglot).
- Executes on each DB individually.
- Presents **per-DB results** and an optional **display-only stacked union** (row-wise concat) with `source_db` provenance.
- **Never** performs cross-DB joins/aggregations. No SQL federation (FDW/linked/external tables).

> Security: This is a local developer scaffold. Do NOT expose publicly without auth/SSL/secrets management.

## Quickstart

1) Create a virtualenv and install deps:
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

2) Run the server:
```bash
python run.py
# or: uvicorn app.api:app --host 0.0.0.0 --port 8000
```

3) Open http://127.0.0.1:5000 to use the minimal UI.

### Adding Connections
- Use a **SQLAlchemy URL/DSN** (examples):
  - `postgresql+psycopg2://user:pass@host:5432/dbname`
  - `mysql+pymysql://user:pass@host:3306/dbname`
  - `mssql+pyodbc:///?odbc_connect=...` (ODBC connection string URL-encoded)
  - `sqlite:///path/to/file.db`
- Region is arbitrary (for display).

### Optional Local LLM (Ollama)
Set env vars before running to enable LLM planning (otherwise heuristic fallback is used):
```
export OLLAMA_URL=http://localhost:11434
export OLLAMA_MODEL=llama3:instruct
```
Planner will try Ollama JSON output; if unavailable or fails, it falls back to heuristic planner.

## Project Layout
```
app/
  api.py            # Flask app + routes
  config.py         # settings
  control_store.py  # SQLite registry for connections + cached metadata
  db_connectors.py  # engine factory + connection testing
  schema_introspect.py  # inspector utilities
  sql_validator.py  # forbidden tokens + sqlglot parsing
  executor.py       # per-DB execution
  merger.py         # stacked view (row-wise concat) with provenance
  llm/
    planner.py      # OllamaJSONPlanner + HeuristicPlanner
  ui/
    templates/index.html
    static/app.js
run.py
```

## Policy Guarantees
- **No cross-DB SQL**: only one SQL per DB; each runs on its own connection.
- **No cross-DB analytics**: stacked view is display-only row-wise concat; includes `source_db` column.
- **NO hardcoding**: all discovery is via **introspection**; planner uses schema info; SQL compiled per dialect at runtime.
