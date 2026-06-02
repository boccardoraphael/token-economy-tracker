import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.environ.get("TOKEN_TRACKER_DB", "token_economy.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS usage_events (
                id                   INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp            DATETIME DEFAULT CURRENT_TIMESTAMP,
                model                TEXT NOT NULL,
                model_display_name   TEXT,
                event_type           TEXT NOT NULL DEFAULT 'prompt',
                description          TEXT,
                department           TEXT,
                user_id              TEXT,
                project              TEXT,
                tags                 TEXT,
                input_tokens         INTEGER DEFAULT 0,
                output_tokens        INTEGER DEFAULT 0,
                cache_read_tokens    INTEGER DEFAULT 0,
                cache_write_tokens   INTEGER DEFAULT 0,
                total_tokens         INTEGER DEFAULT 0,
                input_cost_usd       REAL DEFAULT 0,
                output_cost_usd      REAL DEFAULT 0,
                cache_read_cost_usd  REAL DEFAULT 0,
                cache_write_cost_usd REAL DEFAULT 0,
                total_cost_usd       REAL DEFAULT 0,
                roi_value_usd        REAL,
                roi_notes            TEXT
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_timestamp  ON usage_events(timestamp)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_model      ON usage_events(model)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_department ON usage_events(department)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_project    ON usage_events(project)
        """)
        conn.commit()


def insert_event(data: dict) -> int:
    tags = data.get("tags")
    if isinstance(tags, list):
        tags = json.dumps(tags)

    total_tokens = (
        data.get("input_tokens", 0)
        + data.get("output_tokens", 0)
        + data.get("cache_read_tokens", 0)
        + data.get("cache_write_tokens", 0)
    )

    with get_conn() as conn:
        cursor = conn.execute(
            """
            INSERT INTO usage_events (
                timestamp, model, model_display_name, event_type, description,
                department, user_id, project, tags,
                input_tokens, output_tokens, cache_read_tokens, cache_write_tokens, total_tokens,
                input_cost_usd, output_cost_usd, cache_read_cost_usd, cache_write_cost_usd,
                total_cost_usd, roi_value_usd, roi_notes
            ) VALUES (
                :timestamp, :model, :model_display_name, :event_type, :description,
                :department, :user_id, :project, :tags,
                :input_tokens, :output_tokens, :cache_read_tokens, :cache_write_tokens, :total_tokens,
                :input_cost_usd, :output_cost_usd, :cache_read_cost_usd, :cache_write_cost_usd,
                :total_cost_usd, :roi_value_usd, :roi_notes
            )
            """,
            {
                "timestamp": data.get("timestamp", datetime.utcnow().isoformat()),
                "model": data["model"],
                "model_display_name": data.get("model_display_name"),
                "event_type": data.get("event_type", "prompt"),
                "description": data.get("description"),
                "department": data.get("department"),
                "user_id": data.get("user_id"),
                "project": data.get("project"),
                "tags": tags,
                "input_tokens": data.get("input_tokens", 0),
                "output_tokens": data.get("output_tokens", 0),
                "cache_read_tokens": data.get("cache_read_tokens", 0),
                "cache_write_tokens": data.get("cache_write_tokens", 0),
                "total_tokens": total_tokens,
                "input_cost_usd": data.get("input_cost_usd", 0),
                "output_cost_usd": data.get("output_cost_usd", 0),
                "cache_read_cost_usd": data.get("cache_read_cost_usd", 0),
                "cache_write_cost_usd": data.get("cache_write_cost_usd", 0),
                "total_cost_usd": data.get("total_cost_usd", 0),
                "roi_value_usd": data.get("roi_value_usd"),
                "roi_notes": data.get("roi_notes"),
            },
        )
        conn.commit()
        return cursor.lastrowid


def query_events(
    limit: int = 100,
    offset: int = 0,
    model: str = None,
    department: str = None,
    project: str = None,
    event_type: str = None,
    date_from: str = None,
    date_to: str = None,
) -> list:
    clauses = []
    params = {}
    if model:
        clauses.append("model = :model")
        params["model"] = model
    if department:
        clauses.append("department = :department")
        params["department"] = department
    if project:
        clauses.append("project = :project")
        params["project"] = project
    if event_type:
        clauses.append("event_type = :event_type")
        params["event_type"] = event_type
    if date_from:
        clauses.append("timestamp >= :date_from")
        params["date_from"] = date_from
    if date_to:
        clauses.append("timestamp <= :date_to")
        params["date_to"] = date_to

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    params["limit"] = limit
    params["offset"] = offset

    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM usage_events {where} ORDER BY timestamp DESC LIMIT :limit OFFSET :offset",
            params,
        ).fetchall()
    return [dict(r) for r in rows]


def get_summary() -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*)                AS total_events,
                SUM(total_tokens)       AS total_tokens,
                SUM(input_tokens)       AS total_input_tokens,
                SUM(output_tokens)      AS total_output_tokens,
                SUM(total_cost_usd)     AS total_cost_usd,
                SUM(roi_value_usd)      AS total_roi_value_usd,
                AVG(total_cost_usd)     AS avg_cost_per_event,
                MIN(timestamp)          AS first_event,
                MAX(timestamp)          AS last_event
            FROM usage_events
            """
        ).fetchone()
        summary = dict(row)

    total_cost = summary.get("total_cost_usd") or 0
    total_roi = summary.get("total_roi_value_usd") or 0
    summary["roi_ratio"] = round(total_roi / total_cost, 2) if total_cost > 0 else None
    summary["net_roi_usd"] = round(total_roi - total_cost, 4)
    return summary


def get_daily_spend(days: int = 30) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT
                DATE(timestamp) AS day,
                SUM(total_cost_usd) AS cost_usd,
                SUM(total_tokens)   AS tokens,
                COUNT(*)            AS events
            FROM usage_events
            WHERE timestamp >= DATE('now', :offset)
            GROUP BY day
            ORDER BY day ASC
            """,
            {"offset": f"-{days} days"},
        ).fetchall()
    return [dict(r) for r in rows]


def get_spend_by_model() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT
                model,
                model_display_name,
                SUM(total_cost_usd)  AS cost_usd,
                SUM(total_tokens)    AS tokens,
                COUNT(*)             AS events
            FROM usage_events
            GROUP BY model
            ORDER BY cost_usd DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def get_spend_by_department() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT
                COALESCE(department, 'Unassigned') AS department,
                SUM(total_cost_usd)  AS cost_usd,
                SUM(total_tokens)    AS tokens,
                COUNT(*)             AS events,
                SUM(roi_value_usd)   AS roi_value_usd
            FROM usage_events
            GROUP BY department
            ORDER BY cost_usd DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def get_spend_by_project() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT
                COALESCE(project, 'Unassigned') AS project,
                SUM(total_cost_usd)  AS cost_usd,
                SUM(total_tokens)    AS tokens,
                COUNT(*)             AS events,
                SUM(roi_value_usd)   AS roi_value_usd
            FROM usage_events
            GROUP BY project
            ORDER BY cost_usd DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]
