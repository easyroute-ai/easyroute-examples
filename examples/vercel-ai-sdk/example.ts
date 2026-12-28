import { createProvider, draftText, draftStream } from './provider.ts';

// Explicit opt-in for this metered synthetic request; never live-call in tests.
if (process.env.EASYROUTE_RUN_LIVE !== 'yes' || !process.env.EASYROUTE_API_KEY) {
  console.error('For a metered demo, explicitly set EASYROUTE_RUN_LIVE=yes and EASYROUTE_API_KEY.');
  process.exit(1);
}
const provider = createProvider({ apiKey: process.env.EASYROUTE_API_KEY });
const prompt = 'A fictional customer asks where to find the API documentation.';
try {
  const result = process.argv.includes('--stream') ? await draftStream(provider, prompt) : await draftText(provider, prompt);
  console.log({ reviewRequired: true, ...result });
} catch {
  // Never print raw SDK errors (request metadata or upstream body could be sensitive).
  console.error('Request failed or did not pass draft verification. Check filtered gateway request logs; do not automatically retry.');
  process.exitCode = 1;
}
