"""
Drop-in SDK wrapper for tracking Claude API usage.

Usage:
    from tracker import TokenTracker
    tracker = TokenTracker(department="Engineering", project="ChatBot")

    # Wrap any Anthropic client call
    response = tracker.track(
        client.messages.create(model="claude-sonnet-4-6", ...),
        event_type="prompt",
        description="Summarise customer ticket",
        roi_value_usd=5.00,
    )

    # Or record manually from raw token counts
    tracker.record(
        model="claude-sonnet-4-6",
        input_tokens=1200,
        output_tokens=300,
        event_type="email",
        description="Weekly digest email",
    )
"""

import requests
from datetime import datetime
from pricing import calculate_cost
import database as db


class TokenTracker:
    def __init__(
        self,
        department: str = None,
        project: str = None,
        user_id: str = None,
        api_base: str = None,
    ):
        self.department = department
        self.project = project
        self.user_id = user_id
        self.api_base = api_base  # if set, posts to remote server instead of local DB

    def record(
        self,
        model: str,
        input_tokens: int = 0,
        output_tokens: int = 0,
        cache_read_tokens: int = 0,
        cache_write_tokens: int = 0,
        event_type: str = "prompt",
        description: str = None,
        department: str = None,
        project: str = None,
        user_id: str = None,
        tags: list = None,
        roi_value_usd: float = None,
        roi_notes: str = None,
        timestamp: str = None,
    ) -> dict:
        costs = calculate_cost(
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cache_read_tokens=cache_read_tokens,
            cache_write_tokens=cache_write_tokens,
        )

        payload = {
            "timestamp": timestamp or datetime.utcnow().isoformat(),
            "model": model,
            "model_display_name": costs["model_display_name"],
            "event_type": event_type,
            "description": description,
            "department": department or self.department,
            "project": project or self.project,
            "user_id": user_id or self.user_id,
            "tags": tags or [],
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cache_read_tokens": cache_read_tokens,
            "cache_write_tokens": cache_write_tokens,
            "input_cost_usd": costs["input_cost_usd"],
            "output_cost_usd": costs["output_cost_usd"],
            "cache_read_cost_usd": costs["cache_read_cost_usd"],
            "cache_write_cost_usd": costs["cache_write_cost_usd"],
            "total_cost_usd": costs["total_cost_usd"],
            "roi_value_usd": roi_value_usd,
            "roi_notes": roi_notes,
        }

        if self.api_base:
            resp = requests.post(f"{self.api_base}/api/track", json=payload, timeout=5)
            resp.raise_for_status()
            return resp.json()

        db.init_db()
        event_id = db.insert_event(payload)
        return {"id": event_id, **payload}

    def track(self, anthropic_response, **kwargs) -> object:
        """
        Wraps an Anthropic Messages API response object, records its usage,
        and returns the original response unchanged.
        """
        usage = getattr(anthropic_response, "usage", None)
        if usage:
            self.record(
                model=getattr(anthropic_response, "model", "unknown"),
                input_tokens=getattr(usage, "input_tokens", 0),
                output_tokens=getattr(usage, "output_tokens", 0),
                cache_read_tokens=getattr(usage, "cache_read_input_tokens", 0),
                cache_write_tokens=getattr(usage, "cache_creation_input_tokens", 0),
                **kwargs,
            )
        return anthropic_response
