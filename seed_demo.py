"""
Seed the database with realistic demo data so the dashboard is not empty
on first launch.

Run: python seed_demo.py
"""

import random
from datetime import datetime, timedelta
from database import init_db, insert_event
from pricing import calculate_cost

random.seed(42)

MODELS = [
    "claude-opus-4-8",
    "claude-sonnet-4-6",
    "claude-haiku-4-5",
]

EVENT_TYPES = ["prompt", "email", "api_call", "batch"]

DEPARTMENTS = ["Engineering", "Marketing", "Sales", "Support", "Finance"]

PROJECTS = [
    "CustomerChatbot", "EmailDigest", "CodeReview",
    "SalesAssist", "DataAnalysis", "ContentGen",
]

DESCRIPTIONS = [
    "Summarise support ticket",
    "Draft weekly email digest",
    "Code review feedback",
    "Lead qualification analysis",
    "Quarterly report summary",
    "Product description copy",
    "Bug triage classification",
    "Customer sentiment analysis",
    "Invoice data extraction",
    "Meeting notes summarisation",
]

now = datetime.utcnow()


def make_event(days_ago: int) -> dict:
    model = random.choices(MODELS, weights=[0.15, 0.55, 0.30])[0]
    input_tokens = random.randint(100, 8000)
    output_tokens = random.randint(50, 3000)
    cache_r = random.randint(0, input_tokens // 2) if random.random() > 0.6 else 0
    cache_w = random.randint(0, 500) if random.random() > 0.7 else 0

    costs = calculate_cost(
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cache_read_tokens=cache_r,
        cache_write_tokens=cache_w,
    )

    roi = None
    if random.random() > 0.4:
        roi = round(costs["total_cost_usd"] * random.uniform(3, 20), 4)

    ts = now - timedelta(days=days_ago, hours=random.randint(0, 23), minutes=random.randint(0, 59))

    return {
        "timestamp": ts.isoformat(),
        "model": model,
        "model_display_name": costs["model_display_name"],
        "event_type": random.choice(EVENT_TYPES),
        "description": random.choice(DESCRIPTIONS),
        "department": random.choice(DEPARTMENTS),
        "project": random.choice(PROJECTS),
        "user_id": f"user_{random.randint(1, 20)}",
        "tags": random.sample(["ai", "automation", "internal", "customer", "batch"], k=random.randint(1, 3)),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_read_tokens": cache_r,
        "cache_write_tokens": cache_w,
        **costs,
        "roi_value_usd": roi,
        "roi_notes": "estimated time saved × hourly rate" if roi else None,
    }


if __name__ == "__main__":
    init_db()
    count = 0
    for day in range(90):
        events_today = random.randint(3, 25)
        for _ in range(events_today):
            insert_event(make_event(day))
            count += 1
    print(f"Seeded {count} demo events across 90 days.")
