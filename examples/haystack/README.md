# EasyRoute + Haystack: release-note digest

[Русская версия](README.ru.md) · [Back to examples](../../README.md)

**EasyRoute — AI models at better prices**

Build a genuine Haystack Pipeline using ChatPromptBuilder and OpenAIChatGenerator to summarize supplied fictional release notes for a product manager. No retrieval, external data store, vector embedding calls or delivery. A reviewer checks the summary for accuracy before use.

- API: `https://api.easyroute.space/v1` (Chat Completions)
- Model: `deepseek-v4.1-flash`

- Limit: one call, max 250 completion tokens, no retry, no tool calls.

## Test offline first

From this directory, using Python 3.12:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python test_offline.py
```

**Verified on 2026-12-28:** 8/8 local tests passed using haystack-ai 3.6.0, OpenAI Python SDK 3.76.1 and HTTPX 0.29.0. Real SDK execution uses mock transport; sockets and DNS are blocked. Tests cover valid output, malformed/empty content, model mismatch, truncation, HTTP 429, redirect, explicit live opt-in and dummy-only mock credentials. They check the actual URL, auth, model, token cap and absence of tools. No real API request or charge occurred. These tests do not validate real upstream quality, availability, billing or model provenance.

## Optional live trial

A live call is **billable**. Get a dedicated EasyRoute key (tracked registration link: https://easyroute.space/go/github_haystack), restrict its permitted model and keep it local. Telegram application: https://t.me/easyroute24Bot?start=a_github_haystack. Choose No plan in [standard API pricing](https://easyroute.space/en/pricing), not Ultra.

The [public catalog](https://easyroute.space/en/models) showed DeepSeek V4.1 Flash at **$0.158349 input / $0.633398 output per million tokens** on 2026-12-28 UTC. Example: 1,000 uncached input + 250 output tokens ≈ $0.000317. This is illustrative arithmetic, not an observed bill or guaranteed rate.

```sh
read -rs EASYROUTE_API_KEY
export EASYROUTE_API_KEY
export EASYROUTE_ALLOW_LIVE=YES
python digest.py
unset EASYROUTE_API_KEY EASYROUTE_ALLOW_LIVE
```

The example uses a fixed fictional input. It requires the returned model label and normal stopping condition. The reported model label cannot independently prove provenance; EasyRoute documents fallback routing. The client has a fixed API endpoint, disables ambient proxies and redirects; a mock never reads a real key.

## Documentation

[ChatPromptBuilder](https://docs.haystack.deepset.ai/docs/chatpromptbuilder) · [OpenAIChatGenerator](https://docs.haystack.deepset.ai/docs/openaichatgenerator) · [OpenAITextEmbedder reference](https://docs.haystack.deepset.ai/reference/embedders-api)

[EasyRoute API docs](https://easyroute.space/en/docs) · [Model catalog](https://easyroute.space/en/models) · [Pricing](https://easyroute.space/en/pricing)

Independent integration example; not an official framework provider listing, endorsement or partnership. Original example code is MIT under the repository [LICENSE](../../LICENSE); dependencies retain their licenses, and the EasyRoute brand mark is excluded from the MIT grant.
