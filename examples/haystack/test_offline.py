"""Run actual SDK against a mock transport; no sockets, no paid inference."""
import asyncio
import json
import os
import unittest
from unittest.mock import patch
import httpx

try:
    from extract_product import extract, MODEL
    KIND = "pydantic"
    call = lambda transport=None: asyncio.run(extract(transport=transport))
    GOOD = '{"sku":"LAMP-04","name":"Desk lamp","currency":"USD","price_cents":2490,"stock":12}'
except ModuleNotFoundError as error:
    if error.name != "extract_product":
        raise
    from digest import digest, MODEL
    KIND = "haystack"
    call = lambda transport=None: digest(transport=transport)
    GOOD = "- PDF pagination\n- CSV timezone formatting\n- Legacy v1 retired"

class Tests(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.net = patch("socket.socket.connect", side_effect=AssertionError("Network disabled"))
        self.dns = patch("socket.getaddrinfo", side_effect=AssertionError("DNS disabled"))
        self.net.start()
        self.dns.start()
        self.addCleanup(self.net.stop)
        self.addCleanup(self.dns.stop)

    def transport(self, *, text=GOOD, model=MODEL, finish="stop", status=200):
        def respond(req):
            self.requests.append(req)
            if status == 429:
                return httpx.Response(429, json={"error":{"message":"mock rate limit","type":"rate_limit_error"}})
            if status == 307:
                return httpx.Response(307, headers={"location":"https://other.invalid/secret"})
            return httpx.Response(200, json={"id":"mock","object":"chat.completion","created":123,"model":model,
                "choices":[{"index":0,"message":{"role":"assistant","content":text},"finish_reason":finish}],
                "usage":{"prompt_tokens":20,"completion_tokens":10,"total_tokens":30}})
        return httpx.MockTransport(respond)

    def verify_calls(self):
        self.assertEqual(len(self.requests), 1)
        req = self.requests[0]
        self.assertEqual(str(req.url), "https://api.easyroute.space/v1/chat/completions")
        self.assertEqual(req.headers["authorization"], "Bearer local-test-key")
        payload = json.loads(req.content)
        self.assertEqual(payload["model"], MODEL)
        self.assertEqual(payload["max_tokens"], 250)
        self.assertFalse(payload.get("tools"))

    def test_success(self):
        result = call(self.transport())
        self.assertTrue(result["review_required"])
        self.assertEqual(result["model"], MODEL)
        self.verify_calls()

    def test_model_mismatch(self):
        with self.assertRaises(Exception):
            call(self.transport(model="incorrect"))
        self.verify_calls()

    def test_truncated(self):
        with self.assertRaises(Exception):
            call(self.transport(finish="length"))
        self.verify_calls()

    def test_rate_limit(self):
        with self.assertRaises(Exception):
            call(self.transport(status=429))
        self.verify_calls()

    def test_redirect(self):
        with self.assertRaises(Exception):
            call(self.transport(status=307))
        self.verify_calls()

    def test_malformed(self):
        with self.assertRaises(Exception):
            call(self.transport(text="invalid" if KIND=="pydantic" else ""))
        self.verify_calls()

    def test_guard(self):
        with patch.dict(os.environ, {"EASYROUTE_ALLOW_LIVE":"NO","EASYROUTE_API_KEY":"unused-real-like-key"}):
            with self.assertRaises(RuntimeError):
                call()
        self.assertEqual(len(self.requests),0)

    def test_dummy_only(self):
        with patch.dict(os.environ, {"EASYROUTE_API_KEY":"unused-real-like-key","EASYROUTE_ALLOW_LIVE":"YES"}):
            self.assertTrue(call(self.transport())["review_required"])
        self.verify_calls()

if __name__ == "__main__":
    unittest.main(verbosity=2)
