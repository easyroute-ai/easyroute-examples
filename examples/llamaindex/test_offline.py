"""In-process mock transport: no sockets, no real key and no inference billing."""
import base64
import json
import os
import socket
import struct
import unittest
from unittest.mock import patch

import httpx2

from rag import CHAT_MODEL, EMBED_MODEL, MOCK_KEY, DIMENSIONS, DOCUMENTS, QUESTION, run, require_live_key


class TestRag(unittest.TestCase):
    def setUp(self):
        # A regression must not make a real network call even if credentials
        # happen to exist in the host environment.
        guard = patch.object(socket.socket, "connect", side_effect=AssertionError("Network forbidden in this test"))
        guard.start()
        self.addCleanup(guard.stop)
        addresses = patch("socket.getaddrinfo", side_effect=AssertionError("DNS forbidden in this test"))
        addresses.start()
        self.addCleanup(addresses.stop)

    def mock(self, calls, *, altered_model=False, status=200):
        def response(request):
            self.assertEqual(request.headers["authorization"], "Bearer " + MOCK_KEY)
            self.assertEqual(request.url.host, "api.easyroute.space")
            self.assertEqual(request.url.scheme, "https")
            payload = json.loads(request.content)
            path = request.url.path
            calls.append((path, payload))
            if status != 200:
                return httpx2.Response(status, json={"error": {"message": "mock failure"}})
            if path == "/v1/embeddings":
                self.assertEqual(payload["model"], EMBED_MODEL)
                self.assertEqual(payload.get("dimensions"), DIMENSIONS)
                texts = payload["input"]
                if isinstance(texts, str):
                    texts = [texts]
                data = []
                for i, text in enumerate(texts):
                    self.assertIsInstance(text, str)
                    # Only the fictional Wi-Fi document and question map to the same vector.
                    slot = 1 if "wi-fi" in text.lower() else (0 if "returns" in text.lower() else 2)
                    vector = [float(j == slot) for j in range(DIMENSIONS)]
                    if payload.get("encoding_format") == "base64":
                        vector = base64.b64encode(struct.pack("<" + "f" * DIMENSIONS, *vector)).decode()
                    data.append({"object": "embedding", "embedding": vector, "index": i})
                return httpx2.Response(200, json={"object": "list", "data": data, "model": "wrong-model" if altered_model else EMBED_MODEL, "usage": {"prompt_tokens": 8, "total_tokens": 8}})
            if path == "/v1/chat/completions":
                self.assertEqual(payload["model"], CHAT_MODEL)
                self.assertEqual(payload["max_tokens"], 128)
                self.assertIn("CIRRUS-GUEST", str(payload["messages"]))
                self.assertIn(QUESTION, str(payload["messages"]))
                self.assertNotIn("returns at its reception", str(payload["messages"]))
                return httpx2.Response(200, json={
                    "id": "mock-chat", "object": "chat.completion", "created": 0,
                    "model": CHAT_MODEL, "choices": [{"index": 0, "message": {"role": "assistant", "content": "CIRRUS-GUEST"}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 24, "completion_tokens": 3, "total_tokens": 27},
                })
            self.fail(f"Unexpected API path: {path}")

        return httpx2.MockTransport(response)

    def test_rag_entrypoint(self):
        calls = []
        result = run(MOCK_KEY, mock_transport=self.mock(calls))
        self.assertEqual(result.answer, "CIRRUS-GUEST")
        self.assertEqual(result.context, DOCUMENTS[1])
        self.assertEqual([path for path, _ in calls], ["/v1/embeddings", "/v1/embeddings", "/v1/chat/completions"])

    def test_guard(self):
        transport = self.mock([])
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                require_live_key()
            with self.assertRaises(ValueError):
                run(MOCK_KEY)
        with self.assertRaises(ValueError):
            run("not-a-dummy-key", mock_transport=transport)

    def test_mismatched_model(self):
        calls = []
        with self.assertRaises(Exception):
            run(MOCK_KEY, mock_transport=self.mock(calls, altered_model=True))
        self.assertEqual(len(calls), 1)

    def test_no_automatic_retries_on_429(self):
        calls = []
        with self.assertRaises(Exception):
            run(MOCK_KEY, mock_transport=self.mock(calls, status=429))
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
