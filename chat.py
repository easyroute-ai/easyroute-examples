"""Minimal EasyRoute client using the OpenAI Python SDK."""
import os
import sys
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

from openai import APIStatusError, OpenAI, OpenAIError

LIVE_URL = "https://api.easyroute.space/v1"
MODEL = "deepseek-v4.1-flash"
PROMPT = "Say hello in one short sentence."


def main() -> int:
    base = os.getenv("EASYROUTE_BASE_URL", LIVE_URL)
    key = os.getenv("EASYROUTE_API_KEY", "")
    try:
        parsed = urlsplit(base)
        local_mock = (
            parsed.scheme == "http" and parsed.hostname == "127.0.0.1"
            and parsed.port is not None and parsed.port > 0 and parsed.path == "/v1"
            and not parsed.username and not parsed.password
            and not parsed.query and not parsed.fragment
        )
    except ValueError:
        local_mock = False
    if base == LIVE_URL:
        if os.getenv("EASYROUTE_ALLOW_LIVE") != "YES" or not key.strip() or key == "mock-only":
            print("Metered API: set a local EASYROUTE_API_KEY and EASYROUTE_ALLOW_LIVE=YES.", file=sys.stderr)
            return 2
    elif not local_mock or key != "mock-only":
        print("Refusing unrecognized endpoint or non-mock key at localhost.", file=sys.stderr)
        return 2

    try:
        with OpenAI(api_key=key, base_url=base, max_retries=0, timeout=30.0) as client:
            reply = client.chat.completions.create(
                model=MODEL, messages=[{"role": "user", "content": PROMPT}],
                max_completion_tokens=128,
                extra_body={"easyroute": {"timeout_ms": 25000}},
            )
    except APIStatusError as exc:
        print(f"API request failed (HTTP {exc.status_code}); check balance and key permissions.", file=sys.stderr)
        return 1
    except OpenAIError:
        print("API request failed; check connection and configuration.", file=sys.stderr)
        return 1

    usage = reply.usage
    if usage is not None:
        print(f"Reported usage: {usage.prompt_tokens} input, {usage.completion_tokens} output tokens", file=sys.stderr)
    else:
        print("Reported usage: unknown", file=sys.stderr)
    cost = getattr(usage, "cost", None)
    try:
        amount = Decimal(str(cost)) if cost is not None else None
        if amount is not None and (not amount.is_finite() or amount < 0):
            amount = None
    except (InvalidOperation, ValueError):
        amount = None
    print(f"Reported cost (USD): {amount if amount is not None else 'unknown'}", file=sys.stderr)

    if reply.model != MODEL:
        print("Unexpected response model; inspect request logs or restrict your key's allowed models.", file=sys.stderr)
        return 1
    if not reply.choices:
        print("No choices in API response.", file=sys.stderr)
        return 1
    choice = reply.choices[0]
    if choice.finish_reason != "stop":
        print(f"Unexpected finish reason: {choice.finish_reason or 'missing'}; output withheld.", file=sys.stderr)
        return 1
    content = choice.message.content
    if not isinstance(content, str) or not content.strip():
        print("No text in API response.", file=sys.stderr)
        return 1
    print(content.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
