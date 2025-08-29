from __future__ import annotations
import os, re, json
from typing import Dict, Any, List, Tuple
import requests

def normalize(text: str) -> List[str]:
    tokens = re.findall(r"[A-Za-z0-9_]+", text.lower())
    return [t for t in tokens if len(t) > 2]

class HeuristicPlanner:
    """Fallback planner that uses schema introspection + keyword hits to select DBs and tables,
    and emits naive SQL per DB. Zero hardcoding; uses only provided metadata.
    """
    def __init__(self, default_limit: int = 10000):
        self.default_limit = default_limit

    def plan(self, nl_query: str, catalog_by_db: Dict[str, dict]) -> Dict[str, Any]:
        qtokens = set(normalize(nl_query))
        db_scores: Dict[str, float] = {}
        per_db_sql: List[Dict[str, Any]] = []
        for db_id, meta in catalog_by_db.items():
            score = 0.0
            table_hits: Dict[str, int] = {}
            for col in meta.get("columns", []):
                name = (col.get("name") or "").lower()
                table = (col.get("table") or "")
                schema = col.get("schema")
                for tok in qtokens:
                    if tok in name:
                        score += 1.0
                        table_hits[(schema or "", table)] = table_hits.get((schema or "", table), 0) + 1
            if score > 0:
                db_scores[db_id] = score
                # choose top table by hits
                if table_hits:
                    (schema, table), _ = sorted(table_hits.items(), key=lambda kv: kv[1], reverse=True)[0]
                    ident = f'"{schema}"."{table}"' if schema else f'"{table}"'
                    sql = f"SELECT * FROM {ident} LIMIT {self.default_limit}"
                    per_db_sql.append({
                        "db_id": db_id,
                        "purpose": "heuristic top-hit table scan",
                        "sql": sql,
                        "dialect": "auto"
                    })
        selected = sorted(db_scores, key=db_scores.get, reverse=True)[:5]
        per_db_sql = [s for s in per_db_sql if s["db_id"] in selected]
        return {
            "nl_query": nl_query,
            "db_selection": {
                "selected_db_ids": selected,
                "candidates": [{"db_id": k, "score": v} for k,v in sorted(db_scores.items(), key=lambda kv: kv[1], reverse=True)]
            },
            "combine_mode": "per_db_and_stacked_union",
            "per_db_sql": per_db_sql
        }

class OllamaJSONPlanner:
    """Optional planner that asks a local LLM (Ollama) to output a strict JSON plan.
    Falls back to HeuristicPlanner on failure.
    """
    def __init__(self, base_url: str, model: str, default_limit: int = 10000):
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.heur = HeuristicPlanner(default_limit=default_limit)

    def plan(self, nl_query: str, catalog_by_db: Dict[str, dict]) -> Dict[str, Any]:
        prompt = {
            "role": "user",
            "content": f"""You are a planning assistant. Given the user's NL query and a JSON catalog of multiple databases (schemas/tables/columns),
            select one or more DBs that independently address the prompt. For each selected DB, produce one safe, read-only SQL (SELECT only).
            No cross-DB SQL. Output strict JSON with fields: nl_query, db_selection{{selected_db_ids,candidates}}, combine_mode, per_db_sql[]{{db_id,purpose,sql,dialect}}.
            Default LIMIT {self.heur.default_limit} if none is present. Use double-quoted identifiers. Do not include comments in SQL.
            NL query: {nl_query}
            Catalog: {json.dumps(catalog_by_db)[:20000]}
            """
        }
        try:
            r = requests.post(f"{self.base_url}/api/generate", json={
                "model": self.model,
                "prompt": prompt["content"],
                "format": "json"
            }, timeout=30)
            r.raise_for_status()
            data = r.json()
            # Ollama returns {response: "...json..."} for format=json
            plan = json.loads(data.get("response", "{}"))
            # minimal sanity checks
            if not plan.get("per_db_sql"):
                return self.heur.plan(nl_query, catalog_by_db)
            return plan
        except Exception:
            return self.heur.plan(nl_query, catalog_by_db)
