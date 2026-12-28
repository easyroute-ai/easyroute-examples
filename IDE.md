# Use EasyRoute in Continue and Cline

**EasyRoute — AI models at better prices.** [Pricing](https://easyroute.space/en/pricing)

Standard PAYG example, no subscription (2026-12-28, USD per 1M tokens): DeepSeek V4.1 Flash — $0.158349 input / $0.633398 output. [Current pricing](https://easyroute.space/en/pricing).


[Русская версия](IDE.ru.md)

Independent, key-free examples for the OpenAI-compatible [EasyRoute](https://easyroute.space/go/github_ide) API gateway. Neither IDE needs a dedicated provider implementation for basic chat access. These are community examples, not official partnerships or upstream listings.

| Setting | Value |
| --- | --- |
| Base URL | `https://api.easyroute.space/v1` |
| Chat endpoint | `/chat/completions` (relative to base) |
| Model IDs | `deepseek-v4.1-flash`, `claude-sonnet-5-6` |
| Authentication | Your own EasyRoute API key |

A live request uses paid API balance. Get a separate key via [EasyRoute](https://easyroute.space/go/github_ide) or its [Telegram application](https://t.me/easyroute24Bot?start=a_github_ide); use the **No plan** view on [pricing](https://easyroute.space/en/pricing) for ordinary API use. Restrict allowed models on your key. Check responding-model metadata in your request logs: the gateway documents fallback routing. A requested model ID alone does not establish model provenance. Start with synthetic code or a short plain-chat prompt, not private repositories; do not enable automatic writes/commands.

## Continue (VS Code / JetBrains)

1. Install the official Continue extension. Use its local configuration selector to open `~/.continue/config.yaml` (`%USERPROFILE%\\.continue\\config.yaml` on Windows). Back up an existing config and merge this example's model entries instead of deleting your existing setup.
2. Use [continue.easyroute.yaml](continue.easyroute.yaml) as a configuration example. It declares the built-in `openai` provider, the custom `apiBase`, and two model IDs. It enables only the `chat` role; the starter's 65,536-token context and 2,048-token output are conservative example settings, not advertised model maxima.
3. In your private `~/.continue/.env`, add `EASYROUTE_API_KEY=<your key>` (replace locally). Protect the file; never commit it. Continue IDE extensions do not automatically inherit shell-exported secrets. For CLI use, a process environment variable is supported instead. The public YAML contains only the `${{ secrets.EASYROUTE_API_KEY }}` reference.
4. Reload your IDE if needed, choose a configured EasyRoute model and issue a short Chat request. Verify the usage and response in your EasyRoute dashboard. Agent tools, image handling, edit/apply and autocomplete behavior were not verified against the live provider; don't assume they work solely from the catalog.

Sources: [Continue OpenAI-compatible config](https://docs.continue.dev/customize/model-providers/top-level/openai), [config.yaml reference](https://docs.continue.dev/reference), [local secrets guide](https://docs.continue.dev/faqs#managing-local-secrets-and-environment-variables).

## Cline (manual, recommended first)

1. In Cline's Settings, select **OpenAI Compatible**, not the official OpenAI provider. Use the base URL and either exact model ID above. [cline.easyroute.example.json](cline.easyroute.example.json) is a human-readable reference, not an importable Cline settings file.
2. Enter the key in Cline's secure credential field. Do not store it in your repository. Turn off Azure identity authentication. Set conservative optional limits (e.g. output 2,048, context 65,536), disable automatic action approval, and start in Plan mode with a non-sensitive example prompt. Some editions have distinct Plan and Act settings; configure those deliberately.
3. Check the result, usage and responding model in EasyRoute. Tool calling and actual code editing were not live-tested.

Source: [Cline OpenAI Compatible](https://docs.cline.bot/provider-config/openai-compatible).

### Optional named-provider example (experimental SDK/plugin-enabled Cline)

[cline-easyroute-provider.ts](cline-easyroute-provider.ts) uses the documented plugin `registerProvider` API, exposing `easyroute-example` and the two model IDs. It resolves `EASYROUTE_API_KEY` from the local runtime, not from code. Metadata is a published standard PAYG snapshot dated 2026-12-28; update it if the catalog changes. It is not a billing guarantee. Catalog maximum token limits are not a budget: keep requests short and use the lowest appropriate output cap in your client.

Review the code yourself before installing executable plugins. With a compatible plugin-enabled Cline release and working CLI, the project documents the local install command:

```sh
cline plugin install ./cline-easyroute-provider.ts --cwd .
```

Set the secret locally via your shell or supported provider credential storage, then select the new provider if your host exposes it. This example was typechecked and registered through the released Cline SDK, but the Cline CLI plugin installer and graphical model picker were not tested. If your client does not support provider plugins, use the manual setup above. No official built-in provider or catalog acceptance is claimed.

Source: [Cline custom provider plugin examples](https://github.com/cline/cline/tree/main/sdk/examples/plugins), [Cline SDK model providers](https://github.com/cline/cline/blob/main/docs/sdk/model-providers.mdx).

## Offline validation (no paid inference)

Tested with Node.js 24.24.0 and released `@continuedev/config-yaml` 1.42.0, `@continuedev/openai-adapters` 1.37.0, `@cline/core` / `@cline/llms` 0.2.3, and TypeScript 7.1.2.

To avoid changing this repository's dependencies, copy these files into an empty temporary directory: `continue.easyroute.yaml`, `cline.easyroute.example.json`, `cline-easyroute-provider.ts`, `test_ide_local.mjs`. In that directory:

```sh
npm install --no-save @continuedev/config-yaml@1.42.0 @continuedev/openai-adapters@1.37.0 @cline/core@0.2.3 @cline/llms@0.2.3 typescript@7.1.2 @types/node@22
npx tsc --noEmit --skipLibCheck --module NodeNext --moduleResolution NodeNext --target ES2022 --strict cline-easyroute-provider.ts
node test_ide_local.mjs
```

The test parses the exact YAML with Continue's published schema, verifies the Cline reference and plugin catalog, then executes the actual Continue OpenAI-compatible adapter and Cline registered-provider gateway for both model IDs over a localhost SSE mock. All four mock requests passed with the expected model, path and dummy Header Auth. No real EasyRoute inference or IDE GUI was exercised. The Cline fetch guard refuses any non-local test target. No actual key is needed.

Source docs and pricing: [EasyRoute API](https://easyroute.space/en/docs) · [model IDs](https://easyroute.space/en/models) · [routing](https://easyroute.space/en/docs/models). Original example code is MIT; third-party packages keep their licenses, and the EasyRoute brand mark is excluded from the MIT grant.
