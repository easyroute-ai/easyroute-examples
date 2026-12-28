"""No live traffic: real released Agents SDK + in-process HTTPX2 mock transport."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

import httpx2
from agents import ModelBehaviorError
from openai import APIStatusError, RateLimitError
from support_triage import BASE_URL, MODEL, SYNTHETIC_MESSAGE, classify, make_client

DUMMY = "example-not-a-real-key"
TARGET = BASE_URL + "/chat/completions"


class AgentTests(unittest.IsolatedAsyncioTestCase):
    async def scenario(self, *, reply_model=MODEL, body=None, status=200, expected_error=None):
        requests = []
        if body is None:
            body = {"category":"ORDER_STATUS", "suggested_reply":"Please check your order page."}
        def handler(request):
            self.assertEqual(str(request.url), TARGET)
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.headers.get("authorization"), "Bearer " + DUMMY)
            payload = json.loads(request.content)
            requests.append(payload)
            self.assertEqual(payload["model"], MODEL)
            self.assertEqual(payload.get("max_completion_tokens", payload.get("max_tokens")), 160)
            self.assertFalse(payload.get("stream", False))
            self.assertFalse(payload.get("tools", []))
            self.assertEqual(payload["response_format"]["type"], "json_schema")
            self.assertIn(SYNTHETIC_MESSAGE, json.dumps(payload["messages"]))
            if status == 307:
                return httpx2.Response(307, headers={"location":"https://example.invalid/not-authorized"}, request=request)
            if status != 200:
                return httpx2.Response(status, json={"error":{"message":"test throttling", "type":"rate_limit_error"}}, request=request)
            completion = {"id":"mock-1", "object":"chat.completion", "created":1, "model":reply_model,
                          "choices":[{"index":0, "message":{"role":"assistant","content":json.dumps(body)},"finish_reason":"stop"}],
                          "usage":{"prompt_tokens":28,"completion_tokens":13,"total_tokens":41}}
            return httpx2.Response(200, json=completion, request=request)
        async with make_client(DUMMY, transport=httpx2.MockTransport(handler)) as client:
            if expected_error is not None:
                with self.assertRaises(expected_error):
                    await classify(client, SYNTHETIC_MESSAGE)
            else:
                result = await classify(client, SYNTHETIC_MESSAGE)
                self.assertEqual(result.category, "ORDER_STATUS")
                self.assertEqual(result.suggested_reply, body["suggested_reply"])
        self.assertEqual(len(requests), 1, "request must not retry or call another model")

    async def test_structured_success(self):
        await self.scenario()

    async def test_fallback_reported_model_rejected(self):
        await self.scenario(reply_model="wrong-model", expected_error=ValueError)

    async def test_invalid_category_rejected(self):
        await self.scenario(body={"category":"EXECUTE_REFUND", "suggested_reply":"test"}, expected_error=ModelBehaviorError)

    async def test_rate_limit_not_retried(self):
        await self.scenario(status=429, expected_error=RateLimitError)

    async def test_redirect_not_followed(self):
        await self.scenario(status=307, expected_error=APIStatusError)

    def test_live_opt_in_required(self):
        env = os.environ.copy()
        env.pop("EASYROUTE_ALLOW_LIVE", None)
        env.pop("EASYROUTE_API_KEY", None)
        env.pop("OPENAI_API_KEY", None)
        p = subprocess.run([sys.executable,str(Path(__file__).with_name("support_triage.py"))], env=env, capture_output=True, text=True, timeout=15)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("No request sent", p.stderr)

if __name__ == "__main__":
    unittest.main(verbosity=2)
