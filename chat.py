"""Minimal EasyRoute client using the OpenAI Python SDK."""
import os
import sys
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
            )
    except APIStatusError as exc:
        print(f"API request failed (HTTP {exc.status_code}); check balance and key permissions.", file=sys.stderr)
        return 1
    except OpenAIError:
        print("API request failed; check connection and configuration.", file=sys.stderr)
        return 1

    if reply.model != MODEL:
        print("Unexpected response model; inspect request logs or restrict your key's allowed models.", file=sys.stderr)
        return 1
    if not reply.choices or not reply.choices[0].message.content:
        print("No text in API response.", file=sys.stderr)
        return 1
    print(reply.choices[0].message.content)
    if reply.usage is not None:
        print(f"Reported usage: {reply.usage.prompt_tokens} input, {reply.usage.completion_tokens} output tokens", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
