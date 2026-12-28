import { createOpenAICompatible, type MetadataExtractor } from '@ai-sdk/openai-compatible';
import { generateText, streamText } from 'ai';

const BASE_URL = 'https://api.easyroute.space/v1';
export const MODEL = 'deepseek-v4.1-flash';
const MODEL_IDS = [MODEL, 'claude-sonnet-5-6', 'gpt-6.3-astra'] as const;
export type ModelId = typeof MODEL_IDS[number];
const LIMIT = 200;

function requestBody(args: Record<string, unknown>): Record<string, unknown> {
  const { max_tokens, ...rest } = args;
  if (typeof max_tokens !== 'number' || !Number.isInteger(max_tokens) || max_tokens < 1 || max_tokens > LIMIT) {
    throw new Error('Maximum completion tokens must be between 1 and 200.');
  }
  // AI SDK's released OpenAI-compatible adapter emits max_tokens;
  // EasyRoute text API examples use max_completion_tokens.
  return { ...rest, max_completion_tokens: max_tokens, easyroute: { timeout_ms: 90000 } };
}

type Options = { apiKey: string; fixtureUrl?: string };

function reportedModel(value: unknown): string | undefined {
  if (value && typeof value === 'object' && 'model' in value && typeof value.model === 'string') return value.model;
}

const metadataExtractor: MetadataExtractor = {
  async extractMetadata({ parsedBody }) {
    const model = reportedModel(parsedBody);
    return { easyroute: { reportedModels: model ? [model] : [] } };
  },
  createStreamExtractor() {
    const models = new Set<string>();
    return {
      processChunk(chunk) {
        const model = reportedModel(chunk);
        if (model) models.add(model);
      },
      buildMetadata() {
        return { easyroute: { reportedModels: [...models] } };
      },
    };
  },
};

export function createProvider({ apiKey, fixtureUrl }: Options) {
  if (!apiKey || /[\r\n]/.test(apiKey)) throw new Error('Set a valid EasyRoute API key.');
  const baseURL = fixtureUrl ?? BASE_URL;
  // Test-only loopback override. Never allow a real secret to be sent via arbitrary host.
  if (fixtureUrl) {
    if (!/^http:\/\/127\.0\.0\.1:\d+\/v1$/.test(fixtureUrl) || apiKey !== 'local-fixture-only') {
      throw new Error('Fixture mode only accepts loopback and a dummy credential.');
    }
  }
  const fixedFetch: typeof globalThis.fetch = async (input, init) => {
    const target = input instanceof Request ? input.url : input.toString();
    if (target !== baseURL + '/chat/completions') throw new Error('Unexpected API destination.');
    return globalThis.fetch(input, { ...init, redirect: 'error' });
  };
  const sdk = createOpenAICompatible({
    name: 'easyroute',
    apiKey,
    baseURL,
    includeUsage: true,
    supportsStructuredOutputs: false, // Provider-side JSON Schema compatibility not verified.
    transformRequestBody: requestBody,
    metadataExtractor,
    fetch: fixedFetch,
  });
  return (model: ModelId = MODEL) => {
    if (!MODEL_IDS.includes(model)) throw new Error('Choose one of the three configured model IDs.');
    return sdk(model);
  };
}

function checkModel(requested: string, metadata: { easyroute?: { reportedModels?: unknown } } | undefined) {
  const reported = metadata?.easyroute?.reportedModels;
  if (!Array.isArray(reported) || reported.length !== 1 || reported[0] !== requested) {
    throw new Error('Unexpected response model ID. Inspect gateway logs.');
  }
}

const supportInstructions = 'Draft a brief support response for human review. Do not perform actions, invent policy, or promise refunds. Return only the draft.';

export async function draftText(provider: ReturnType<typeof createProvider>, prompt: string, model: ModelId = MODEL) {
  const result = await generateText({
    model: provider(model),
    system: supportInstructions,
    prompt,
    maxOutputTokens: LIMIT,
    maxRetries: 0,
    abortSignal: AbortSignal.timeout(110_000),
  });
  checkModel(model, result.providerMetadata);
  if (result.finishReason !== 'stop' || !result.text) throw new Error('Incomplete or empty draft; review manually.');
  return { text: result.text, model: result.response.modelId, usage: result.usage };
}

export async function draftStream(provider: ReturnType<typeof createProvider>, prompt: string, model: ModelId = MODEL) {
  const result = streamText({
    model: provider(model),
    system: supportInstructions,
    prompt,
    maxOutputTokens: LIMIT,
    maxRetries: 0,
    abortSignal: AbortSignal.timeout(110_000),
  });
  // Process SSE chunks but buffer before releasing the draft for human review.
  let draft = '';
  for await (const part of result.textStream) draft += part;
  const response = await result.response;
  checkModel(model, await result.providerMetadata);
  if ((await result.finishReason) !== 'stop' || !draft) throw new Error('Incomplete or empty stream; review manually.');
  return { text: draft, model: response.modelId, usage: await result.usage };
}
