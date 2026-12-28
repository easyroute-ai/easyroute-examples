# EasyRoute with LlamaIndex — source example

**EasyRoute — AI models at better prices.** [Pricing](https://easyroute.space/en/pricing)


[Русский](README.ru.md)

A runnable Python example of retrieval-augmented generation (RAG) with real LlamaIndex SDK classes and an in-memory vector index. It embeds three **fictional** library documents via EasyRoute, retrieves the most relevant document for one fixed question, and passes only that retrieved text plus the question to a chat model. No real customer data, external vector database or additional service account is needed.

## Offline test (no credentials or inference charges)

Python 3.12 and a terminal:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python test_offline.py
```

The tests use the official SDKs and a mock HTTP transport, not a hand-written similarity replacement. Socket connections and DNS are blocked within the tests. They verify document ingestion and query embeddings (two requests), a single chat completion with the retrieved Wi-Fi document, the model IDs, token limit, no paid calls without explicit opt-in, no real key in mock mode, rejection of a different reported model, and no retry after HTTP 429. The mock vector semantics are engineered for the fixture and not a real retrieval quality benchmark.

## Optional live test

A live test is billable: both document/query embedding and chat consume EasyRoute API balance. Use a dedicated, restricted API key from your [EasyRoute account](https://easyroute.space/go/github_llamaindex) and approve the small test budget before running. Verify current rates in [pricing](https://easyroute.space/en/pricing); the standard API balance applies to embeddings, not a coding plan. To avoid exposing the key in a command or process argument (Bash/Zsh):

```sh
read -rs EASYROUTE_API_KEY
export EASYROUTE_API_KEY
export EASYROUTE_ALLOW_LIVE=YES
python rag.py
unset EASYROUTE_API_KEY EASYROUTE_ALLOW_LIVE
```

The example always targets `https://api.easyroute.space/v1` for both endpoints:
- `POST /v1/embeddings`, model `text-embedding-3-small`, 1,536 dimensions.
- `POST /v1/chat/completions`, model `deepseek-v4.1-flash`, completion cap 128 tokens.

Public USD rates checked 28 Dec 2026 (per 1 million tokens; **No plan** for standard API): embeddings small $0.014395 input (no output charge), embeddings large $0.095970 input; DeepSeek Flash $0.158349 input / $0.633398 output. These are published catalog values, not observed charges. See [pricing](https://easyroute.space/en/pricing) and select No plan. Rates may change.

The public EasyRoute catalog and embeddings documentation also list `text-embedding-3-large` (3,072 dimensions). Switching embedding models requires rebuilding your vector index; do not mix vectors from different models. This sample deliberately keeps the model fixed. The docs describe one-text limit 8,192 input tokens. A conservative byte-based tokenizer is used for these tiny synthetic chunks to avoid fetching a tokenizer resource; it is not a billing token counter.

The HTTP client restricts requests to these paths on the fixed HTTPS host, ignores environment proxies, rejects a mismatched model ID and sets redirects off, timeout 30 seconds, no automatic SDK retry. Errors in the CLI are summarized without revealing credentials or upstream response bodies. Model-ID validation detects a reported fallback, not the identity of the deployed weights. If access to the model or API changes, the example fails closed.

Do not send sensitive documents to a third-party API without the appropriate rights and data-processing safeguards. The offline mock tests passed; live API, cost, model identity, and retrieval quality have **not** been tested.

## Documentation

- [EasyRoute embeddings API](https://easyroute.space/en/docs/embeddings)
- [EasyRoute model catalog](https://easyroute.space/en/models)
- [LlamaIndex OpenAILike SDK reference](https://developers.llamaindex.ai/python/framework-api-reference/llms/openai_like/)
- [LlamaIndex OpenAILikeEmbedding SDK reference](https://developers.llamaindex.ai/python/framework-api-reference/embeddings/openai_like/)

New example code and docs: [MIT License](LICENSE), Copyright (c) 2026 EasyRoute. Dependencies retain their licenses; the EasyRoute name, logo and brand marks are not licensed under MIT.
