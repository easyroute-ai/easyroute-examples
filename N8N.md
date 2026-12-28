# Draft a support reply with EasyRoute in n8n

This independent example uses n8n's built-in HTTP Request and Edit Fields nodes. It is not an official n8n partnership or integration. It starts manually, creates one fictional support ticket, asks the API for a short plain-text draft, and produces a review-only record. It never sends a customer message.

## Import and run

1. Download [easyroute-support-draft.n8n.json](easyroute-support-draft.n8n.json) and open a new workflow in your own n8n instance. Use the workflow menu → **Import JSON** / **Import from File** (wording varies by version).
2. Open **Draft with EasyRoute**. The URL is preconfigured as `https://api.easyroute.space/v1/chat/completions`; model `deepseek-v4.1-flash`, completion cap 200. The workflow has no stored credential. Under **Authentication → Generic Credential Type → Header Auth**, create a dedicated credential. Set Name `Authorization` and Value `Bearer <your EasyRoute API key>` in n8n's credential form, not in the exported JSON. Confirm redirects remain disabled.
3. Obtain the key at [EasyRoute](https://easyroute.space/go/github) or the [Telegram application](https://t.me/easyroute24Bot?start=a_github). Restrict its permitted models to the intended model. See [model routing](https://easyroute.space/en/docs/models). **Running a live request is metered and uses paid balance**; see [standard API pricing](https://easyroute.space/en/pricing), selecting No plan.
4. Run the workflow manually with the included synthetic ticket. Inspect **Review draft**: ticket ID, draft text, requested/actual model check (`response_model`), token usage if reported and review status. If a different model responds, it discards the draft and flags manual review. Always review before sending or acting on any AI-generated content. This example has no automated send node and is inactive by default.
5. Replace the fictional ticket only after configuring your data-handling, access, and retention requirements. Do not send confidential customer data or paste secrets into workflow nodes.

## Reproduce the offline validation

Verified locally with self-hosted **n8n 2.50.20** and Node.js 24.24.0. The exact unbound JSON passed a CLI import/export round-trip (nodes, connections and inactive state matched). Two separate mock runs passed: a matching model returns the draft for review; a mismatched model returns an empty draft and `manual_review_required`. Header Auth and request body were checked at the mock server. Browser-editor import and real API inference were not tested.

Install a supported self-hosted n8n version in an isolated environment (not an existing production database). See [n8n's npm instructions](https://docs.n8n.io/hosting/installation/npm/) and [Server CLI](https://docs.n8n.io/hosting/cli-commands/). Run:

```sh
python validate_n8n_local.py /absolute/path/to/n8n
```

The validator imports the exact unbound public template, creates a separate temporary copy and dummy Header Auth credential, points that copy at `127.0.0.1`, and uses the real Server CLI to execute success and fallback-model scenarios. It never calls the paid API or modifies your existing n8n storage. It checks both request bodies and final output. A mock test does not establish actual model provenance or quality.

## References

- [n8n workflow import/export](https://docs.n8n.io/workflows/export-import/)
- [HTTP Request](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)
- [Header Auth credentials](https://docs.n8n.io/integrations/builtin/credentials/httprequest/)
- [Edit Fields](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.set/)
- [EasyRoute API documentation](https://easyroute.space/en/docs)

Original example code: MIT, consistent with this repository's LICENSE. n8n and third-party components retain their own licenses.
