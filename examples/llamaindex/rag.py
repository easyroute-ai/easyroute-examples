"""Small LlamaIndex retrieval-augmented generation example for EasyRoute."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass

BASE_URL = "https://api.easyroute.space/v1"
CHAT_MODEL = "deepseek-v4.1-flash"
EMBED_MODEL = "text-embedding-3-small"
DIMENSIONS = 1536
MOCK_KEY = "offline-test-fixture"
DOCUMENTS = [
    "The fictional Cirrus Library accepts returns at its reception desk until 18:00 on weekdays.",
    "The fictional Cirrus Library's visitor Wi-Fi network is named CIRRUS-GUEST.",
    "The fictional Cirrus Library lends books for fourteen days. Readers can renew once.",
]
QUESTION = "What is the visitor Wi-Fi network at the fictional Cirrus Library?"


@dataclass(frozen=True)
class Result:
    answer: str
    context: str


def require_live_key() -> str:
    if os.getenv("EASYROUTE_ALLOW_LIVE") != "YES":
        raise ValueError("Live use disabled. Set EASYROUTE_ALLOW_LIVE=YES and configure a dedicated API key.")
    key = os.getenv("EASYROUTE_API_KEY", "").strip()
    if not key or key in {MOCK_KEY, "YOUR_KEY"} or any(ch.isspace() for ch in key):
        raise ValueError("Configure EASYROUTE_API_KEY with your dedicated EasyRoute credential.")
    return key


def run(api_key: str, *, mock_transport=None) -> Result:
    # There is never a caller-provided base URL: the destination is fixed.
    # Transport injection is restricted to the dummy key so tests cannot expose a real key.
    if mock_transport is None:
        if api_key != require_live_key():
            raise ValueError("Use the configured live API key only.")
    elif api_key != MOCK_KEY:
        raise ValueError("Only the offline dummy credential may be used with a mock transport.")

    import httpx2
    from llama_index.core import Document, Settings, VectorStoreIndex
    from llama_index.core.llms import ChatMessage, MessageRole
    from llama_index.core.node_parser import SentenceSplitter
    from llama_index.embeddings.openai_like import OpenAILikeEmbedding
    from llama_index.llms.openai_like import OpenAILike

    # Conservatively count UTF-8 bytes for chunk sizing, not billing. Avoids
    # downloading tokenizer assets during the tiny synthetic demonstration.
    byte_tokenizer = lambda text: list(text.encode("utf-8"))
    Settings.tokenizer = byte_tokenizer

    def validate_request(request):
        if (request.url.scheme != "https" or request.url.host != "api.easyroute.space"
                or request.url.path not in {"/v1/embeddings", "/v1/chat/completions"}):
            raise ValueError("Unexpected API destination.")

    def validate_response(response):
        if response.status_code != 200:
            return
        response.read()
        data = response.json()
        expected = EMBED_MODEL if response.request.url.path == "/v1/embeddings" else CHAT_MODEL
        if data.get("model") != expected:
            raise ValueError("The returned model ID differs from the requested model.")

    # No redirects or automatic API retries; do not read proxy environment.
    with httpx2.Client(
        transport=mock_transport,
        timeout=30.0,
        follow_redirects=False,
        trust_env=False,
        event_hooks={"request": [validate_request], "response": [validate_response]},
    ) as transport_client:
        embeddings = OpenAILikeEmbedding(
            model_name=EMBED_MODEL, api_base=BASE_URL, api_key=api_key,
            dimensions=DIMENSIONS, embed_batch_size=3, max_retries=0,
            timeout=30.0, http_client=transport_client,
        )
        llm = OpenAILike(
            model=CHAT_MODEL, api_base=BASE_URL, api_key=api_key,
            context_window=4096, is_chat_model=True, is_function_calling_model=False,
            max_tokens=128, temperature=0.0, max_retries=0,
            timeout=30.0, http_client=transport_client,
        )
        index = VectorStoreIndex.from_documents(
            [Document(text=doc) for doc in DOCUMENTS],
            embed_model=embeddings,
            transformations=[SentenceSplitter(chunk_size=256, chunk_overlap=0, tokenizer=byte_tokenizer)],
            show_progress=False,
        )
        nodes = index.as_retriever(similarity_top_k=1).retrieve(QUESTION)
        if not nodes:
            raise ValueError("No document was retrieved.")
        context = nodes[0].node.get_content()
        answer = llm.chat([
            ChatMessage(role=MessageRole.SYSTEM, content="Answer using only the supplied fictional context. If the context lacks the answer, say so."),
            ChatMessage(role=MessageRole.USER, content=f"Context:\n{context}\n\nQuestion:\n{QUESTION}"),
        ])
        text = answer.message.content
        if not isinstance(text, str) or not text.strip():
            raise ValueError("No text completion returned.")
        return Result(answer=text, context=context)


def main() -> int:
    try:
        result = run(require_live_key())
    except Exception:
        # Avoid logging raw provider response bodies or API credentials.
        print("RAG request not completed. Verify explicit live opt-in, key, allowed models and API balance.", file=sys.stderr)
        return 1
    print(result.answer)
    print("\nRetrieved context:", result.context)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
