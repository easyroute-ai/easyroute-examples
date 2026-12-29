"""Approximate standard PAYG token cost, not the API's reported charge."""
from decimal import Decimal, InvalidOperation
from collections.abc import Mapping


def estimate_usd(usage: Mapping | None, rates: Mapping) -> Decimal | None:
    """Return None if usage or a rate for consumed tokens is missing.

    Rates are USD per million tokens. The caller supplies verified standard
    PAYG rates and normalized usage counters (no subscription discounts).
    prompt_tokens includes cache reads/writes; completion_tokens includes
    reasoning. Cache counts must be disjoint and supplied explicitly (zero
    only if the API/caller has established that there were none).
    """
    if usage is None:
        return None
    def count(name):
        x = usage.get(name)
        if x is None:
            return None
        if type(x) is not int or x < 0:
            raise ValueError(f"{name} must be a non-negative integer")
        return x
    prompt, cached, written, output = (count(x) for x in (
        "prompt_tokens", "cache_read_tokens", "cache_write_tokens", "completion_tokens"))
    if None in (prompt, cached, written, output):
        return None
    if cached + written > prompt:
        raise ValueError("Cache tokens cannot exceed prompt tokens")
    total = Decimal(0)
    for name, tokens in (("input", prompt-cached-written), ("cache_read", cached),
                         ("cache_write", written), ("output", output)):
        value = rates.get(name)
        if value is None:
            if tokens:
                return None
            continue
        try:
            rate = Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise ValueError(f"Invalid {name} rate") from None
        if not rate.is_finite() or rate < 0:
            raise ValueError(f"Invalid {name} rate")
        total += tokens * rate
    return total / Decimal(1_000_000)
