# EasyRoute with the Vercel AI SDK

**EasyRoute — AI models at better prices.** [Pricing](https://easyroute.space/en/pricing)


[Русский](README.ru.md) · [Open EasyRoute](https://easyroute.space/go/github_vercel_ai) · [API docs](https://easyroute.space/en/docs)

Create a support-reply draft with one call to an OpenAI-compatible gateway. This independent example uses Vercel's released `ai` and `@ai-sdk/openai-compatible` packages, not the Vercel AI Gateway. It does not send customer messages, invoke tools, or act on a draft.

## Run locally

Requires Node.js 24 and npm.

```sh
npm ci --ignore-scripts
npm run typecheck
npm test
```

The tests are completely independent of your EasyRoute account and use only dummy credentials and a localhost HTTP fixture. Eight actual SDK tests pass for the pinned `ai@7.1.21` and `@ai-sdk/openai-compatible@3.0.112`, including real SSE decoding, stream usage, mismatched/missing model labels, incomplete results, no retry for a 500 response, no redirect, and rejection of an unsafe fixture URL. No paid requests were made.

Only if you want a metered test, create a separate model-restricted EasyRoute key, check your balance, set it in your local environment without committing it, and explicitly opt in:

```sh
EASYROUTE_RUN_LIVE=yes npm run demo
# or stream the API response internally before returning a reviewed draft:
EASYROUTE_RUN_LIVE=yes npm run demo -- --stream
```

Both modes require `EASYROUTE_API_KEY` to be present in the environment. The example only sends a fictional ticket. Real inference and provider quality have not been tested by the authors.

## How it works

`provider.ts` constructs an AI SDK OpenAI-compatible provider at the fixed `https://api.easyroute.space/v1` endpoint. It uses actual SDK chat-completion requests and changes the adapter's `max_tokens` field to EasyRoute's documented `max_completion_tokens`. This sample bounds output at 200 tokens, requests a 90-second gateway timeout, sets a 110-second local timeout, and disables SDK-level retries and redirects. A timeout or failure does not guarantee the upstream request was free; inspect the gateway records before retrying.

```ts
import { createProvider, draftText, draftStream } from './provider.ts';

const provider = createProvider({ apiKey: process.env.EASYROUTE_API_KEY! });

const draft = await draftText(provider, 'Fictional ticket: Where are the API docs?');
// Alternative: use draftStream(provider, prompt) instead of draftText.
```

The typed helper returns a draft with text, model ID and reported SDK usage. It buffers streaming text until a completed result can be reviewed, and checks model labels from the actual JSON response or all SSE chunks that report a model. Missing or inconsistent labels and incomplete/empty drafts are rejected. These labels do not attest to the underlying model's provenance. A model-restricted key offers an additional control. The sample does not enable provider-side JSON Schema/structured generation, images, embeddings or tools; those require separate model/API capability validation.

## Pricing and application links

EasyRoute offers prepaid pay-as-you-go API usage; the example package is free. As a dated pricing example, on 28 December 2026 the Standard/no-plan DeepSeek V4.1 Flash catalog rate was $0.158 per million input tokens and $0.633 per million output tokens. Check the [current pricing](https://easyroute.space/en/pricing) and select No plan to see current API rates; subscription and cache terms differ. Actual billed usage should be verified in EasyRoute, not estimated from the demo alone. [Get an EasyRoute key](https://easyroute.space/go/github_vercel_ai).

Project references: [model catalog](https://easyroute.space/en/models), [routing](https://easyroute.space/en/docs/models), [rules](https://easyroute.space/en/docs/rules). See also the [AI SDK's compatible provider documentation](https://ai-sdk.dev/providers/openai-compatible-providers).

## Status and license

This is an independent example, not a registered AI SDK Community Provider, not an npm package, and not affiliated with Vercel. The official [custom provider guide](https://ai-sdk.dev/providers/community-providers/custom-providers) requires maintaining a public source repository and npm package before proposing a community-provider documentation PR. No registration or external proposal has been made.

Original code and documentation: [MIT](LICENSE). The license does not cover EasyRoute or third-party branding or alter dependency licenses.
