import OpenAI from "openai";

const LIVE_URL = "https://api.easyroute.space/v1";
const MODEL = "deepseek-v4.1-flash";
const PROMPT = "Say hello in one short sentence.";

function isLocalMock(base: string): boolean {
  try {
    const url = new URL(base);
    return url.protocol === "http:" && url.hostname === "127.0.0.1" &&
      url.port !== "" && Number(url.port) > 0 && url.pathname === "/v1" &&
      !url.username && !url.password && !url.search && !url.hash;
  } catch { return false; }
}

async function main(): Promise<number> {
  const base = process.env.EASYROUTE_BASE_URL ?? LIVE_URL;
  const key = process.env.EASYROUTE_API_KEY ?? "";
  if (base === LIVE_URL) {
    if (process.env.EASYROUTE_ALLOW_LIVE !== "YES" || !key.trim() || key === "mock-only") {
      console.error("Metered API: set a local EASYROUTE_API_KEY and EASYROUTE_ALLOW_LIVE=YES.");
      return 2;
    }
  } else if (!isLocalMock(base) || key !== "mock-only") {
    console.error("Refusing unrecognized endpoint or non-mock key at localhost.");
    return 2;
  }
  const client = new OpenAI({ apiKey: key, baseURL: base, maxRetries: 0, timeout: 30_000 });
  try {
    const reply = await client.chat.completions.create({
      model: MODEL, messages: [{ role: "user", content: PROMPT }],
      max_completion_tokens: 128,
    });
    if (reply.model !== MODEL) {
      console.error("Unexpected response model; inspect request logs or restrict your key's allowed models.");
      return 1;
    }
    const content = reply.choices[0]?.message.content;
    if (!content) {
      console.error("No text in API response.");
      return 1;
    }
    console.log(content);
    if (reply.usage) console.error(`Reported usage: ${reply.usage.prompt_tokens} input, ${reply.usage.completion_tokens} output tokens`);
    return 0;
  } catch (error) {
    if (error instanceof OpenAI.APIError && error.status) {
      console.error(`API request failed (HTTP ${error.status}); check balance and key permissions.`);
    } else {
      console.error("API request failed; check connection and configuration.");
    }
    return 1;
  }
}

main().then((status) => { process.exitCode = status; });
