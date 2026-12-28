# EasyRoute support triage for self-hosted Flowise

**EasyRoute — AI models at better prices.** [Open EasyRoute](https://easyroute.space/go/github_flowise)

Standard PAYG example, no subscription (2026-12-28, USD per 1M tokens): DeepSeek V4.1 Flash — $0.158349 input / $0.633398 output. [Current pricing](https://easyroute.space/en/pricing).


[Русская версия](README.ru.md)

A three-node example: **Prompt Template + OpenAI Custom Model → LLM Chain**. It classifies a synthetic support message and suggests a next step for a human. It has no CRM, messaging, order lookup, or other action nodes. This is a community example, not an official Flowise provider integration or production-ready customer support system.

## Import and configure

1. Use a maintained, patched, self-hosted Flowise version that contains `OpenAI Custom Model` (node v4), `Prompt Template` (v1) and `LLM Chain` (v3). See [Flowise security advisories](https://github.com/FlowiseAI/Flowise/security/advisories). Keep it private, not exposed to the public internet.
2. In a new **Chatflow**, use the canvas import/load chatflow option to load `EasyRoute-support-triage.Chatflow.json`. Do not overwrite an existing flow. If your version's canvas differs, recreate the two edges using the settings below.
3. In the OpenAI Custom Model node, create an **OpenAI API credential** for the EasyRoute key. Use a dedicated restricted key. Never share an exported credential, API key, or raw customer message.
4. Confirm the Base Path is the exact HTTPS URL `https://api.easyroute.space/v1` (not `/chat/completions`). Model Name: `deepseek-v4.1-flash`. The model node's Max Tokens is 160, temperature 0.2, streaming disabled, timeout 20,000 ms. Verify the model exists in the current catalog.
5. Save in a private workspace. **A real chat request uses paid API balance**, so do not run it unless you have approved the spend. Try only synthetic data, e.g. `Where can I track my order?`; expected output is a category `ORDER_STATUS` and a human next step, not a lookup of any real order. Model output is not guaranteed.

The example includes an ordinary prompt, not a policy enforcement boundary. When building a real support system, authenticate the caller, validate outputs and model IDs, isolate available data, restrict endpoint overrides, set rate limits, and never let the LLM authorize an action. Disable arbitrary override of the model Base Path and keep third-party credentials scoped to their intended destination. Additional attempts can incur costs; the example makes no guarantees about the runtime's underlying retry policy.

## Verification

Run `python validate.py` from this folder. Static checks confirm graph, input/output anchors, link references, one bound prompt variable, explicit fixed endpoint and model, no credential or action nodes. **No Flowise runtime import, runtime model invocation, network inference, latency or quality testing was performed.** The node/anchor conventions were checked against the pinned upstream source. The original flow definition was authored independently, not exported from a running Flowise UI.

## References

- [EasyRoute API and model documentation](https://easyroute.space/en/docs), [models](https://easyroute.space/en/models), [pricing](https://easyroute.space/en/pricing)
- [Flowise custom OpenAI base URL documentation](https://docs.flowiseai.com/integrations/langchain/chat-models/azure-chatopenai)
- [Flowise custom model source, pinned](https://github.com/FlowiseAI/Flowise/blob/9291856d1ea4a4ceea9f8fef8ce14f4f6c81e8eb/packages/components/nodes/chatmodels/ChatOpenAICustom/ChatOpenAICustom.ts)
- [Flowise contribution guide](https://docs.flowiseai.com/contributing); [project wind-down notice](https://github.com/FlowiseAI/Flowise/discussions/6727), August 13, 2026 (new PRs no longer accepted). Share on a maintained community fork only if it has a relevant contribution route; otherwise host this example in EasyRoute's own repository. Do not present this as an official marketplace listing.

Original EasyRoute flow definition and example documentation are available under the repository MIT license. Upstream Flowise code is not included; its license and node references are documented in `UPSTREAM.md`.
