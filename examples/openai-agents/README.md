# Customer support triage with EasyRoute and OpenAI Agents SDK

**EasyRoute — AI models at better prices.** [Pricing](https://easyroute.space/en/pricing)

Standard PAYG example, no subscription (2026-12-28, USD per 1M tokens): DeepSeek V4.1 Flash — $0.158349 input / $0.633398 output. [Current pricing](https://easyroute.space/en/pricing).


[Русская версия](README.ru.md)

This original example uses OpenAI Agents SDK with an explicit `OpenAIChatCompletionsModel` and an `AsyncOpenAI` client configured for the EasyRoute OpenAI-compatible endpoint. One bounded agent classifies a synthetic customer message into a typed category and drafts a reply for human review. It has no tools, handoffs, shell access, external sends, order lookup, or refund actions. It is not an official integration or a deployed customer support product.

## Test locally, without inference charges

Python 3.12+ is required. From this directory:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v test_offline.py
```

The dependency snapshot pins the tested release OpenAI Agents SDK 0.30.0, OpenAI Python 3.76.1, HTTPX2 2.18.4 and their transitive dependencies. The tests run the real Agents SDK on an in-process HTTP transport mock. Six passed: strict structured response, mismatched responding model rejected, invalid category rejected, a 429 is not retried, redirects not followed, and explicit live opt-in required. Tests check one call, endpoint, dummy Authorization header, model ID, 160-token output cap, no tools and structured JSON-schema request. No real model was asked to generate content, no actual API credentials are needed and no request leaves the process. Dependency installation may require network access; that is not inference.

## Optional paid request

A real invocation consumes your EasyRoute balance. Standard API/SDK rates are on the [pricing page](https://easyroute.space/en/pricing); use No plan for ordinary pay-as-you-go. Obtain a dedicated API key via [EasyRoute](https://easyroute.space/go/github_agents_sdk), with restricted allowed models. In Bash or zsh:

```sh
read -rs EASYROUTE_API_KEY
export EASYROUTE_API_KEY
export EASYROUTE_ALLOW_LIVE=YES
python support_triage.py
unset EASYROUTE_API_KEY EASYROUTE_ALLOW_LIVE
```

The request is a fixed synthetic sentence. No actual customer data is needed. Configure `support_triage.py` only in your own development copy. The fixed API URL is `https://api.easyroute.space/v1`, model `deepseek-v4.1-flash`, Chat Completions endpoint. Ensure the model supports the needed strict JSON response-format capability; compatibility of this exact live model with the structured schema has **not** been tested. On an error or misreported model the program fails closed without printing upstream error bodies or credentials.

## Integration considerations

- One agent and one turn, output capped at 160 tokens; explicit retries disabled at both client and SDK level, redirects disabled, proxy environment ignored. The gateway may have its own routing/billing behavior; output cap is not a complete spend limit. Do not use the demo as an automated customer-response or account-action system.
- This standalone process replaces the default tracing provider with one containing no exporter and disables tracing. If integrating into an existing application, review that application's tracing configuration instead of silently replacing its global provider. Do not send customer data to third-party tracing or model providers without suitable authorization and controls.
- The response hook verifies the returned model ID matches the chosen ID. This cannot independently prove underlying model provenance. Validate output, restrict keys, authenticate users, use data minimization and retain human review.
- Usage-based pricing depends on selected model, actual input/output tokens and the current rates; no claim that inference is free. No live response speed, quality or availability was measured.

## References

- [OpenAI Agents SDK: models and non-OpenAI providers](https://openai.github.io/openai-agents-python/models/)
- [OpenAI Agents SDK: model settings](https://openai.github.io/openai-agents-python/ref/model_settings/), [configuration](https://openai.github.io/openai-agents-python/config/), [released version 0.30.0](https://pypi.org/project/openai-agents/0.30.0/)
- [EasyRoute docs](https://easyroute.space/en/docs), [model catalog](https://easyroute.space/en/models), [pricing](https://easyroute.space/en/pricing)

Original code and documentation use the repository MIT license. SDKs/dependencies retain their own licenses. No brand assets are included; the EasyRoute mark is outside the MIT license. OpenAI and the Agents SDK are separate from EasyRoute; no partnership or upstream approval is claimed.
