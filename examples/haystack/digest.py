"""Summarize fictional release notes through a real Haystack pipeline."""
import os
# Haystack telemetry is intentionally disabled BEFORE importing the library.
os.environ["HAYSTACK_TELEMETRY_ENABLED"] = "false"
from haystack import Pipeline
from haystack.components.builders import ChatPromptBuilder
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret

BASE_URL = "https://api.easyroute.space/v1"
MODEL = "deepseek-v4.1-flash"
NOTES = "Fictional version 2.3: PDF exports now paginate. CSV export fixes timezone formatting. Legacy v1 export is retired."

def digest(*, transport=None):
    if transport is None:
        if os.getenv("EASYROUTE_ALLOW_LIVE") != "YES":
            raise RuntimeError("Live API access requires EASYROUTE_ALLOW_LIVE=YES")
        key = os.environ["EASYROUTE_API_KEY"]
        if not key.strip():
            raise RuntimeError("Empty API key")
    else:
        key = "local-test-key"

    builder = ChatPromptBuilder(template=[
        ChatMessage.from_system("Summarize fictional release notes for a product manager in three bullets. Do not invent dates, versions or features."),
        ChatMessage.from_user("Release notes: {{ notes }}")], required_variables=["notes"])
    options = {"trust_env": False, "follow_redirects": False}
    if transport is not None:
        options["transport"] = transport
    generator = OpenAIChatGenerator(api_key=Secret.from_token(key), model=MODEL,
                                    api_base_url=BASE_URL, timeout=30, max_retries=0,
                                    generation_kwargs={"max_tokens": 250}, http_client_kwargs=options)
    pipeline = Pipeline()
    pipeline.add_component("prompt", builder)
    pipeline.add_component("llm", generator)
    pipeline.connect("prompt.prompt", "llm.messages")
    replies = pipeline.run({"prompt": {"notes": NOTES}})["llm"]["replies"]
    if len(replies) != 1 or replies[0].meta.get("model") != MODEL or replies[0].meta.get("finish_reason") != "stop":
        raise ValueError("Unexpected reply count, model or finish reason")
    reply = replies[0]
    if not reply.text or reply.tool_calls:
        raise ValueError("Empty digest or unexpected tool call")
    return {"review_required": True, "digest": reply.text, "model": reply.meta["model"]}

if __name__ == "__main__":
    import json
    print(json.dumps(digest(), indent=2))
