# Token Economy Tracker

A cost-per-token USD tracker and ROI dashboard for Claude AI. Track every prompt, email, and API call your company makes — broken down by model, department, and project — so you can measure AI spend and return on investment in real time.

![Dashboard](https://img.shields.io/badge/dashboard-dark%20mode-6c63ff?style=flat-square) ![Python](https://img.shields.io/badge/python-3.10%2B-blue?style=flat-square) ![Flask](https://img.shields.io/badge/flask-3.0-lightgrey?style=flat-square) ![SQLite](https://img.shields.io/badge/database-sqlite-003B57?style=flat-square)

---

## What it does

- **Tracks every Claude API call** — input tokens, output tokens, cache read/write tokens
- **Calculates USD cost automatically** using up-to-date Anthropic pricing for all models
- **Attributes spend** to departments, projects, and users
- **Measures ROI** — log the value generated per call and see your ROI ratio and net return
- **Live dashboard** — charts, KPI cards, filterable events table, and one-click CSV export
- **Drop-in SDK** — wrap any `anthropic.messages.create()` call with one line of code

---

## Supported models and pricing

| Model | Input (per 1M) | Output (per 1M) | Cache Read | Cache Write |
|---|---|---|---|---|
| Claude Opus 4.8 | $15.00 | $75.00 | $1.50 | $18.75 |
| Claude Sonnet 4.6 | $3.00 | $15.00 | $0.30 | $3.75 |
| Claude Haiku 4.5 | $0.80 | $4.00 | $0.08 | $1.00 |
| Claude 3.5 Sonnet | $3.00 | $15.00 | $0.30 | $3.75 |
| Claude 3.5 Haiku | $0.80 | $4.00 | $0.08 | $1.00 |

Pricing is configured in `pricing.py` — update it any time Anthropic changes rates.

---

## Quick start

**1. Install dependencies**
```bash
pip install flask anthropic requests
```

**2. (Optional) Seed with demo data**
```bash
python seed_demo.py
```
This generates 90 days of realistic usage across 5 departments and 6 projects so the dashboard renders immediately.

**3. Start the server**
```bash
python app.py
```

Open **http://localhost:5000** in your browser.

---

## Dashboard

The dashboard gives you six KPI cards at the top:

| Card | Description |
|---|---|
| Total Spend | Cumulative USD cost across all events |
| Total Tokens | Combined input + output + cache tokens |
| Total Events | Number of prompts / emails / API calls logged |
| Avg Cost / Event | Mean USD cost per logged call |
| ROI Ratio | Total value generated ÷ total spend |
| Net ROI | Total value generated − total spend (USD) |

Below the KPIs: a daily spend bar chart, three doughnut charts (by model, department, project), and a paginated events table with filters.

---

## Drop-in SDK

Wrap any Anthropic API call to auto-record its usage and cost:

```python
import anthropic
from tracker import TokenTracker

client = anthropic.Anthropic()
tracker = TokenTracker(department="Engineering", project="CustomerChatbot")

response = tracker.track(
    client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": "Summarise this ticket..."}],
    ),
    event_type="prompt",
    description="Support ticket summarisation",
    roi_value_usd=4.50,  # optional: estimated value of this call
)
```

Or log manually from raw token counts:

```python
tracker.record(
    model="claude-sonnet-4-6",
    input_tokens=1200,
    output_tokens=300,
    event_type="email",
    description="Weekly digest email",
    department="Marketing",
    project="EmailDigest",
)
```

---

## REST API

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/track` | Record a usage event |
| `GET` | `/api/usage` | Paginated event list (filterable) |
| `GET` | `/api/stats` | Overall summary (spend, tokens, ROI) |
| `GET` | `/api/stats/daily?days=30` | Daily spend for last N days |
| `GET` | `/api/stats/by-model` | Spend breakdown by model |
| `GET` | `/api/stats/by-department` | Spend breakdown by department |
| `GET` | `/api/stats/by-project` | Spend breakdown by project |
| `GET` | `/api/models` | Full pricing reference |
| `GET` | `/api/pricing/estimate` | Cost estimate without saving |
| `GET` | `/api/export/csv` | Download all events as CSV |

### Example: log an event via curl

```bash
curl -X POST http://localhost:5000/api/track \
  -H "Content-Type: application/json" \
  -d '{
    "model": "claude-sonnet-4-6",
    "input_tokens": 1500,
    "output_tokens": 400,
    "event_type": "prompt",
    "description": "Lead qualification",
    "department": "Sales",
    "project": "SalesAssist",
    "roi_value_usd": 12.00
  }'
```

### Example: get overall stats

```bash
curl http://localhost:5000/api/stats
```

```json
{
  "total_events": 847,
  "total_tokens": 4821033,
  "total_cost_usd": 9.4821,
  "total_roi_value_usd": 134.50,
  "avg_cost_per_event": 0.0000112,
  "roi_ratio": 14.18,
  "net_roi_usd": 125.02,
  "first_event": "2026-03-04T08:12:44",
  "last_event": "2026-06-02T15:30:11"
}
```

---

## Project structure

```
token-economy-tracker/
├── app.py            # Flask REST API and dashboard entrypoint
├── tracker.py        # Drop-in SDK wrapper for Anthropic API calls
├── database.py       # SQLite schema and aggregate queries
├── pricing.py        # Model pricing configuration
├── seed_demo.py      # Demo data generator (90 days)
├── requirements.txt  # Python dependencies
├── templates/
│   └── dashboard.html
└── static/
    ├── style.css
    └── app.js
```

---

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `TOKEN_TRACKER_DB` | `token_economy.db` | Path to the SQLite database file |

---

## License

MIT
