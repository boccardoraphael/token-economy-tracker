"""
Claude model pricing configuration (USD per 1M tokens).
Update these rates when Anthropic changes pricing.
"""

MODELS = {
    "claude-opus-4-8": {
        "display_name": "Claude Opus 4.8",
        "input": 15.00,
        "output": 75.00,
        "cache_write": 18.75,
        "cache_read": 1.50,
    },
    "claude-opus-4-5": {
        "display_name": "Claude Opus 4.5",
        "input": 15.00,
        "output": 75.00,
        "cache_write": 18.75,
        "cache_read": 1.50,
    },
    "claude-sonnet-4-6": {
        "display_name": "Claude Sonnet 4.6",
        "input": 3.00,
        "output": 15.00,
        "cache_write": 3.75,
        "cache_read": 0.30,
    },
    "claude-sonnet-4-5": {
        "display_name": "Claude Sonnet 4.5",
        "input": 3.00,
        "output": 15.00,
        "cache_write": 3.75,
        "cache_read": 0.30,
    },
    "claude-haiku-4-5-20251001": {
        "display_name": "Claude Haiku 4.5",
        "input": 0.80,
        "output": 4.00,
        "cache_write": 1.00,
        "cache_read": 0.08,
    },
    "claude-haiku-4-5": {
        "display_name": "Claude Haiku 4.5",
        "input": 0.80,
        "output": 4.00,
        "cache_write": 1.00,
        "cache_read": 0.08,
    },
    "claude-3-5-sonnet-20241022": {
        "display_name": "Claude 3.5 Sonnet",
        "input": 3.00,
        "output": 15.00,
        "cache_write": 3.75,
        "cache_read": 0.30,
    },
    "claude-3-5-haiku-20241022": {
        "display_name": "Claude 3.5 Haiku",
        "input": 0.80,
        "output": 4.00,
        "cache_write": 1.00,
        "cache_read": 0.08,
    },
}

UNKNOWN_MODEL = {
    "display_name": "Unknown Model",
    "input": 3.00,
    "output": 15.00,
    "cache_write": 3.75,
    "cache_read": 0.30,
}


def get_pricing(model: str) -> dict:
    model_lower = model.lower()
    if model_lower in MODELS:
        return MODELS[model_lower]
    for key, val in MODELS.items():
        if key in model_lower or model_lower in key:
            return val
    return UNKNOWN_MODEL


def calculate_cost(
    model: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    cache_read_tokens: int = 0,
    cache_write_tokens: int = 0,
) -> dict:
    pricing = get_pricing(model)
    per_million = 1_000_000

    input_cost = (input_tokens / per_million) * pricing["input"]
    output_cost = (output_tokens / per_million) * pricing["output"]
    cache_read_cost = (cache_read_tokens / per_million) * pricing["cache_read"]
    cache_write_cost = (cache_write_tokens / per_million) * pricing["cache_write"]
    total = input_cost + output_cost + cache_read_cost + cache_write_cost

    return {
        "input_cost_usd": round(input_cost, 8),
        "output_cost_usd": round(output_cost, 8),
        "cache_read_cost_usd": round(cache_read_cost, 8),
        "cache_write_cost_usd": round(cache_write_cost, 8),
        "total_cost_usd": round(total, 8),
        "model_display_name": pricing["display_name"],
    }


def list_models() -> list:
    return [{"model_id": k, **v} for k, v in MODELS.items()]
