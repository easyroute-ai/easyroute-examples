<p align="center"><img src="logo.png" alt="EasyRoute logo" width="96"></p>

# EasyRoute API examples

[Русская версия](README.ru.md)

**EasyRoute — AI models at better prices**

Working Python and TypeScript starter clients for [EasyRoute](https://easyroute.space/go/github), an OpenAI-compatible AI API gateway. The examples use the official OpenAI SDKs with EasyRoute's endpoint, a local API key and the published model ID `deepseek-v4.1-flash`.

- Base URL: `https://api.easyroute.space/v1`
- API: Chat Completions
- [API documentation](https://easyroute.space/en/docs) · [SDK setup](https://easyroute.space/en/docs/sdk) · [Models](https://easyroute.space/en/models) · [Pricing](https://easyroute.space/en/pricing)

**Standard pay-as-you-go pricing example (28 December 2026 UTC):** DeepSeek V4.1 Flash, $0.158349 per million input tokens and $0.633398 per million output tokens. No plan, no subscription included; [check current rates](https://easyroute.space/en/pricing) before making requests.

## Try a starter

Prerequisites: Python 3.12+ or Node.js 22+ with npm. Clone this repository, then run from its root.

**A live request uses paid API balance.** Choose **No plan** on the pricing page for standard API/SDK rates. Create a dedicated API key via [EasyRoute](https://easyroute.space/go/github) or the [Telegram application](https://t.me/easyroute24Bot?start=a_github). Restrict its allowed models when testing model identity. Keep the key in your local secret manager or shell; never commit or share it.

In Bash or zsh, enter the key without displaying it:

```sh
read -rs EASYROUTE_API_KEY
export EASYROUTE_API_KEY
export EASYROUTE_ALLOW_LIVE=YES
```

### Python

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python chat.py
```

### TypeScript

```sh
npm ci
npm run build
npm start
```

Both clients send a short synthetic greeting request with a 128-token completion cap and no automatic retries. They print the returned text and the API-reported token usage, if available. The Python starter additionally reports API-supplied cost (unknown when absent) on stderr before validation, with a 25-second EasyRoute routing timeout and a 30-second SDK timeout. It withholds text unless the requested model returns a nonblank completion with finish reason `stop`. The API may route to another model after errors; the examples reject a mismatched response model ID. That check does not independently establish model provenance. See [routing and model selection](https://easyroute.space/en/docs/models).

### Optional approximate token-cost calculation (Python)

The helper [estimate_cost.py](estimate_cost.py) estimates standard API costs only, not the reported charge or subscription pricing. Use current, verified No plan rates in USD per million tokens; normalize the API's counters before calling. The example numbers below are fictional rates and counters:

```python
from estimate_cost import estimate_usd
usage = dict(prompt_tokens=100, cache_read_tokens=20, cache_write_tokens=10,
             completion_tokens=40)
rates = dict(input="1", cache_read="0.1", cache_write="1.5", output="2")
print(estimate_usd(usage, rates))  # Decimal("0.000167") approximate USD
```

Cache-read and write tokens are disjoint subsets of prompt tokens; completion tokens already include reasoning. Missing counters or rates for consumed tokens mean unknown (`None`); invalid/overlapping counts are rejected. Use API-reported cost when present; absent cost never means zero.

## Test without credentials or inference charges

Install dependencies using the commands above (Python virtual environment and TypeScript `npm ci`/`build`), **do not run a live starter**, then run:

```sh
python test_offline.py
```

The test creates a localhost mock with a dummy key, runs both real starter entrypoints, checks the request schema and response handling, and tests refusal of fallback-model mismatches, throttling, non-mock keys at localhost and live requests without explicit opt-in. It never calls EasyRoute or sends real credentials. A successful mock is not a live availability or model-quality guarantee.

## n8n automation example

[Draft a support reply for human review](N8N.md) using built-in n8n nodes. Download the [workflow JSON](easyroute-support-draft.n8n.json). Verified with self-hosted n8n 2.50.20: CLI import/export and nine localhost mock runs (valid, mismatch, incomplete/filtered/tool-call/missing finish, blank, API error and absent cost). No live inference; manual review only.

## IDE and command-line setup

See the [IDE setup guide](IDE.md) ([Russian](IDE.ru.md)) for configuring EasyRoute in compatible development tools. The guide is a configuration reference, not a claim of official partnerships.

## Flowise community example

[Classify synthetic support requests with self-hosted Flowise](examples/flowise/README.md) ([Russian](examples/flowise/README.ru.md)); [chatflow JSON](examples/flowise/EasyRoute-support-triage.Chatflow.json), [static validator](examples/flowise/validate.py), and [validation report](examples/flowise/validation.txt). Three nodes, no action nodes or embedded credentials. Static graph checks pass; Flowise runtime import and live inference were not tested. The upstream project [announced its wind-down](https://github.com/FlowiseAI/Flowise/discussions/6727) on August 13, 2026 and no longer accepts new PRs. Use only a maintained, patched self-hosted deployment. This is an independent community example, not an official integration.

## Languages and web frameworks

| Language | Built with |
| --- | --- |
| [Go](examples/go/README.md) | OpenAI Go SDK |
| [PHP](examples/php/README.md) | openai-php/client |
| [Laravel](examples/laravel/README.md) | official Laravel AI SDK |
| [Rust](examples/rust/README.md) | plain HTTP with reqwest |
| [Java](examples/java/README.md) | OpenAI Java SDK |
| [Spring Boot](examples/spring-boot/README.md) | Spring AI |
| [C# / .NET](examples/dotnet/README.md) | OpenAI .NET SDK |
| [Ruby](examples/ruby/README.md) | OpenAI Ruby SDK |

Each example shows timeouts, error handling and the cost of a request. The tests need no key and make no paid requests: they run against a local stand-in, not the live API.

## Additional frameworks

| Framework | Test status |
| --- | --- |
| [LangChain / LangGraph](examples/langchain/README.md) | 10 local SDK/graph tests passed; no live inference |
| [LlamaIndex](examples/llamaindex/README.md) | Local embedding and RAG mock tests passed; no live retrieval quality claim |
| [Vercel AI SDK](examples/vercel-ai-sdk/README.md) | 8 local SDK tests passed, including SSE; no live inference |
| [OpenAI Agents SDK](examples/openai-agents/README.md) | 6 local real-SDK mock tests passed; no live inference |
| [PydanticAI](examples/pydanticai/README.md) | 8 local SDK tests; typed product extraction, no live inference |
| [Haystack](examples/haystack/README.md) | 8 local SDK tests; release-note digest, no live inference |

## Additional repositories

| Project | Status |
| --- | --- |
| [Dify provider plugin](https://github.com/easyroute-ai/easyroute-dify) | Public source; local tests passed; Marketplace not submitted |
| [Botpress integration](https://github.com/easyroute-ai/easyroute-botpress) | Public source preview; build/SDK/mock tests; not deployed or listed on Hub |
| [Make integration](https://github.com/easyroute-ai/easyroute-make) | Public source preview; 10 local tests; no Marketplace acceptance claimed |
| [n8n community node](https://github.com/easyroute-ai/n8n-nodes-easyroute) | Public source; lint/build and 4 runtime mocks; not published to npm |

## Resources

- [EasyRoute](https://easyroute.space/go/github) / [Telegram application](https://t.me/easyroute24Bot?start=a_github)
- [OpenAI Python SDK](https://github.com/openai/openai-python)
- [OpenAI Node.js/TypeScript SDK](https://github.com/openai/openai-node)

## License

The original example code is provided under the [MIT License](LICENSE). Dependencies retain their respective licenses. The EasyRoute logo and brand mark are not licensed under MIT.
