"""
Token Economy Tracker — Flask REST API
Run: python app.py
"""

import csv
import io
import json
from flask import Flask, request, jsonify, send_from_directory, Response

import database as db
from pricing import calculate_cost, list_models

app = Flask(__name__, static_folder="static", template_folder="templates")


@app.before_request
def ensure_db():
    db.init_db()


# ── Track a usage event ───────────────────────────────────────────────────────

@app.post("/api/track")
def track():
    """
    Record a single token usage event.

    Required fields: model
    Optional: event_type, description, department, project, user_id, tags,
              input_tokens, output_tokens, cache_read_tokens, cache_write_tokens,
              roi_value_usd, roi_notes, timestamp

    Costs are computed server-side from token counts; any cost fields in the
    request body are ignored.
    """
    body = request.get_json(force=True, silent=True) or {}

    model = body.get("model")
    if not model:
        return jsonify({"error": "model is required"}), 400

    costs = calculate_cost(
        model=model,
        input_tokens=int(body.get("input_tokens", 0)),
        output_tokens=int(body.get("output_tokens", 0)),
        cache_read_tokens=int(body.get("cache_read_tokens", 0)),
        cache_write_tokens=int(body.get("cache_write_tokens", 0)),
    )

    event = {
        **body,
        **costs,
        "model_display_name": costs["model_display_name"],
    }

    event_id = db.insert_event(event)
    return jsonify({"id": event_id, "total_cost_usd": costs["total_cost_usd"]}), 201


# ── Query events ──────────────────────────────────────────────────────────────

@app.get("/api/usage")
def usage():
    """Paginated list of raw usage events with optional filters."""
    events = db.query_events(
        limit=int(request.args.get("limit", 100)),
        offset=int(request.args.get("offset", 0)),
        model=request.args.get("model"),
        department=request.args.get("department"),
        project=request.args.get("project"),
        event_type=request.args.get("event_type"),
        date_from=request.args.get("date_from"),
        date_to=request.args.get("date_to"),
    )
    return jsonify(events)


# ── Aggregate stats ───────────────────────────────────────────────────────────

@app.get("/api/stats")
def stats():
    """Overall summary: total spend, total tokens, ROI ratio."""
    return jsonify(db.get_summary())


@app.get("/api/stats/daily")
def stats_daily():
    """Daily spend for the last N days (default 30)."""
    days = int(request.args.get("days", 30))
    return jsonify(db.get_daily_spend(days))


@app.get("/api/stats/by-model")
def stats_by_model():
    return jsonify(db.get_spend_by_model())


@app.get("/api/stats/by-department")
def stats_by_department():
    return jsonify(db.get_spend_by_department())


@app.get("/api/stats/by-project")
def stats_by_project():
    return jsonify(db.get_spend_by_project())


# ── Pricing reference ─────────────────────────────────────────────────────────

@app.get("/api/models")
def models():
    """Return all configured model pricing."""
    return jsonify(list_models())


@app.get("/api/pricing/estimate")
def pricing_estimate():
    """
    Quick cost estimate without saving.
    Query params: model, input_tokens, output_tokens, cache_read_tokens, cache_write_tokens
    """
    model = request.args.get("model", "claude-sonnet-4-6")
    costs = calculate_cost(
        model=model,
        input_tokens=int(request.args.get("input_tokens", 0)),
        output_tokens=int(request.args.get("output_tokens", 0)),
        cache_read_tokens=int(request.args.get("cache_read_tokens", 0)),
        cache_write_tokens=int(request.args.get("cache_write_tokens", 0)),
    )
    return jsonify(costs)


# ── CSV export ────────────────────────────────────────────────────────────────

@app.get("/api/export/csv")
def export_csv():
    """Download all usage events as a CSV file."""
    events = db.query_events(limit=100_000)
    if not events:
        return jsonify({"error": "no data to export"}), 404

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=events[0].keys())
    writer.writeheader()
    writer.writerows(events)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=token_economy_export.csv"},
    )


# ── Dashboard (SPA entrypoint) ────────────────────────────────────────────────

@app.get("/")
def dashboard():
    return send_from_directory("templates", "dashboard.html")


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    db.init_db()
    print("Token Economy Tracker running at http://localhost:5000")
    app.run(debug=True, port=5000)
