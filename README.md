<p align="center"><img src="logo.png" alt="EasyRoute logo" width="96"></p>

# EasyRoute API examples

[Русская версия](README.ru.md)

Working Python and TypeScript starter clients for [EasyRoute](https://easyroute.space/go/github), an OpenAI-compatible AI API gateway. The examples use the official OpenAI SDKs with EasyRoute's endpoint, a local API key and the published model ID `deepseek-v4.1-flash`.

- Base URL: `https://api.easyroute.space/v1`
- API: Chat Completions
- [API documentation](https://easyroute.space/en/docs) · [SDK setup](https://easyroute.space/en/docs/sdk) · [Models](https://easyroute.space/en/models) · [Pricing](https://easyroute.space/en/pricing)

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

Both clients send a short synthetic greeting request with a 128-token completion cap and no automatic retries. They print the returned text and the API-reported token usage, if available. The API may route to another model after errors; the examples reject a mismatched response model ID. That check does not independently establish model provenance. See [routing and model selection](https://easyroute.space/en/docs/models).

## Test without credentials or inference charges

Install dependencies using the commands above (Python virtual environment and TypeScript `npm ci`/`build`), **do not run a live starter**, then run:

```sh
python test_offline.py
```

The test creates a localhost mock with a dummy key, runs both real starter entrypoints, checks the request schema and response handling, and tests refusal of fallback-model mismatches, throttling, non-mock keys at localhost and live requests without explicit opt-in. It never calls EasyRoute or sends real credentials. A successful mock is not a live availability or model-quality guarantee.

## n8n automation example

[Draft a support reply for human review](N8N.md) using built-in n8n nodes. Download the [workflow JSON](easyroute-support-draft.n8n.json). Verified with self-hosted n8n 2.50.20: CLI import/export and two localhost mock runs (matching and mismatched responding model). No live inference; manual review only.

## IDE and command-line setup

See the [IDE setup guide](IDE.md) ([Russian](IDE.ru.md)) for configuring EasyRoute in compatible development tools. The guide is a configuration reference, not a claim of official partnerships.

## Flowise community example

[Classify synthetic support requests with self-hosted Flowise](examples/flowise/README.md) ([Russian](examples/flowise/README.ru.md)); [chatflow JSON](examples/flowise/EasyRoute-support-triage.Chatflow.json), [static validator](examples/flowise/validate.py), and [validation report](examples/flowise/validation.txt). Three nodes, no action nodes or embedded credentials. Static graph checks pass; Flowise runtime import and live inference were not tested. The upstream project [announced its wind-down](https://github.com/FlowiseAI/Flowise/discussions/6727) on August 13, 2026 and no longer accepts new PRs. Use only a maintained, patched self-hosted deployment. This is an independent community example, not an official integration.

## Resources

- [EasyRoute](https://easyroute.space/go/github) / [Telegram application](https://t.me/easyroute24Bot?start=a_github)
- [OpenAI Python SDK](https://github.com/openai/openai-python)
- [OpenAI Node.js/TypeScript SDK](https://github.com/openai/openai-node)

## License

The original example code is provided under the [MIT License](LICENSE). Dependencies retain their respective licenses. The EasyRoute logo and brand mark are not licensed under MIT.
