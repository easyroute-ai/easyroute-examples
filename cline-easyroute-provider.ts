/** Independent named-provider example for Cline's plugin runtime.
 * API requirements: https://github.com/cline/cline/tree/main/sdk/examples/plugins
 * The provider supports an OpenAI-compatible Chat Completions endpoint.
 * Catalog limits and standard PAYG USD/1M costs: easyroute.space/en/models, 2026-12-28.
 * No key is embedded; the runtime resolves EASYROUTE_API_KEY locally.
 */
import { type AgentPlugin, Llms } from "@cline/core";

export const PROVIDER_ID = "easyroute-example";
export const BASE_URL = "https://api.easyroute.space/v1";
export const API_KEY_ENV = "EASYROUTE_API_KEY";
export const DEFAULT_MODEL = "deepseek-v4.1-flash";

// Capabilities are advertised by the public catalog; not independently live-tested.
const models: Record<string, Llms.ModelInfo> = {
  [DEFAULT_MODEL]: {
    id: DEFAULT_MODEL,
    name: "DeepSeek V4.1 Flash",
    contextWindow: 1_048_576,
    maxTokens: 393_216,
    capabilities: ["streaming", "tools", "reasoning"],
    pricing: { input: 0.158349, output: 0.633398, cacheRead: 0.005999 },
  },
  "claude-sonnet-5-6": {
    id: "claude-sonnet-5-6",
    name: "Claude Sonnet 5.6",
    contextWindow: 1_000_000,
    maxTokens: 128_000,
    capabilities: ["streaming", "tools", "reasoning"],
    pricing: { input: 1.253599, output: 6.202016, cacheRead: 0.1, cacheWrite: 1.566998 },
  },
};

export function makeCollection(): Llms.ModelCollection {
  return {
    provider: {
      id: PROVIDER_ID,
      name: "EasyRoute (example)",
      description: "Independent configuration for the EasyRoute API gateway.",
      protocol: "openai-chat",
      client: "openai-compatible",
      baseUrl: BASE_URL,
      defaultModelId: DEFAULT_MODEL,
      env: [API_KEY_ENV],
      capabilities: ["streaming", "tools", "reasoning"],
      source: "file",
    },
    models,
  };
}

const plugin: AgentPlugin = {
  name: "easyroute-provider-example",
  manifest: { capabilities: ["providers"], providerIds: [PROVIDER_ID] },
  setup(api: { registerProvider(contribution: { name: string; description: string; metadata: Record<string, unknown> }): void }) {
    Llms.registerProvider(makeCollection());
    api.registerProvider({
      name: PROVIDER_ID,
      description: "EasyRoute OpenAI-compatible example provider",
      metadata: { baseUrl: BASE_URL, apiKeyEnv: API_KEY_ENV, defaultModelId: DEFAULT_MODEL, modelIds: Object.keys(models) },
    });
  },
};
export default plugin;
