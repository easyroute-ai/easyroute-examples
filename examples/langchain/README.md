# EasyRoute + LangChain / LangGraph: review-only support drafts

**EasyRoute — AI models at better prices.** [Pricing](https://easyroute.space/en/pricing)


[Русская версия](README.ru.md) · [Back to examples](../../README.md)

A small Python workflow for AI-assisted customer support. It passes one fictional ticket to an EasyRoute Chat Completions model through LangChain's `ChatOpenAI`, then uses a deterministic LangGraph review node to either retain a draft for a human or discard it and flag specialist review.

```text
START → draft (one model request) → review (local validation) → END
```

The example has no tools, shell access, delivery integration, checkpoint storage or automatic replies. Every retained draft needs a human's approval outside this example. Model categorization can be wrong; the local checks don't guarantee a correct classification or answer.

| Setting | Value |
| --- | --- |
| API base URL | `https://api.easyroute.space/v1` |
| Model IDs | `deepseek-v4.1-flash` (default), `claude-sonnet-5-6` |
| Protocol | OpenAI-compatible Chat Completions |
| Calls | One request, 250 completion-token cap, no retries |

## Run locally

Python 3.12 is the tested environment. From this repository's root:

```sh
python -m venv examples/langchain/.venv
. examples/langchain/.venv/bin/activate
python -m pip install -r examples/langchain/requirements.txt
```

**Running a real request uses paid API balance.** Get a dedicated key through [EasyRoute](https://easyroute.space/go/github_langchain) or the [Telegram application](https://t.me/easyroute24Bot?start=a_github_langchain). Restrict which models the key may use. See [standard API pricing](https://easyroute.space/en/pricing) (No plan). Keep the key local; never commit it or send it to anyone.

Example standard PAYG rates verified in the [public model catalog](https://easyroute.space/en/models) on 2026-12-28 UTC (USD per million input/output tokens, **not Ultra or another subscription**):

| Model | Input | Output | Example 1,000 input + 250 output tokens |
| --- | ---: | ---: | ---: |
| `deepseek-v4.1-flash` | $0.158349 | $0.633398 | ~$0.000317 |
| `claude-sonnet-5-6` | $1.253599 | $6.202016 | ~$0.002804 |

Illustrative uncached arithmetic only, not a quote or observed charge; actual token counts, routing and tariffs may differ. See [current pricing](https://easyroute.space/en/pricing).

In Bash or zsh, enter the key without displaying it:

```sh
read -rs EASYROUTE_API_KEY
export EASYROUTE_API_KEY
export EASYROUTE_ALLOW_LIVE=YES
# Optional: export EASYROUTE_MODEL=claude-sonnet-5-6
python examples/langchain/support_review.py
unset EASYROUTE_API_KEY EASYROUTE_ALLOW_LIVE
```

The script uses a fixed fictional ticket about API documentation. It prints a JSON record with review status, category/priority when available, model labels, draft text, reason and provider-reported token counts when available. `draft_ready_for_review` means a person must review the unsent draft. `manual_review_required` means no draft is retained. Sensitive categories, high priority, errors, malformed/truncated output and mismatched model metadata all discard the draft. The key is never printed. The client requires a direct HTTPS connection, disables environment proxies and redirects, and disables external LangSmith tracing for this example.

EasyRoute documents fallback routing. The example refuses a response whose model ID or optional `X-EasyRoute-Model` header differs from the requested ID. This catches reporting mismatches; it does not independently authenticate the underlying model. See [routing documentation](https://easyroute.space/en/docs/models).

## Offline tests (no paid request)

Install the dependencies above, then run the test without enabling live access:

```sh
python examples/langchain/test_offline.py
```

The tests use the actual LangChain model class, LangGraph graph runtime and the script's entrypoint against an isolated localhost HTTP mock with a dummy-only key. They verify both published model IDs, request path and auth, completion cap, specialist override, malformed JSON, truncated response, wrong model or routing header, HTTP error with no retry, and the refusal to send a real key to a mock or proceed without explicit live opt-in. They do not test real model availability, cost reconciliation or output quality.

**Verified on 2026-12-28:** all 10 local integration tests passed using Python 3.12.16, `langchain-openai` 1.8.11 and `langgraph` 1.3.6. The suite additionally verifies that HTTP redirects are not followed and ambient proxies do not receive the request.

## Sources

- [LangChain OpenAI-compatible chat models](https://docs.langchain.com/oss/python/integrations/chat)
- [ChatOpenAI reference](https://reference.langchain.com/python/langchain-openai/chat_models/base/ChatOpenAI)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [EasyRoute API documentation](https://easyroute.space/en/docs) · [model catalog](https://easyroute.space/en/models)

This is an independent example, not an official LangChain/LangGraph provider listing or partnership. Original example code is MIT per the repository [LICENSE](../../LICENSE); dependencies retain their licenses and the EasyRoute brand mark is excluded from the MIT grant.
