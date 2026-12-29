"""Integration-test both actual starter entrypoints against a localhost mock."""
import json
import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from decimal import Decimal
from estimate_cost import estimate_usd

ROOT = Path(__file__).resolve().parent
MODEL = "deepseek-v4.1-flash"
DUMMY_KEY = "mock-only"


class MockHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append((self.path, self.headers.get("Authorization"), body))
        if self.server.mode == "error":
            result = {"error": {"message": "Simulated rate limit", "type": "rate_limit_error", "code": "rate_limit_exceeded"}}
            self.send_response(429)
        else:
            result = {
                "id": "chatcmpl-offline-test", "object": "chat.completion", "created": 1,
                "model": "unexpected-model" if self.server.mode == "fallback" else MODEL,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "Hello from the local mock!"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 9, "completion_tokens": 6, "total_tokens": 15},
            }
            mode = self.server.mode
            if mode in ("length", "content_filter", "tool_calls", "missing"):
                result["choices"][0]["finish_reason"] = None if mode == "missing" else mode
            elif mode == "blank":
                result["choices"][0]["message"]["content"] = "   "
            elif mode == "no_choices":
                result["choices"] = []
            elif mode == "trim":
                result["choices"][0]["message"]["content"] = "  Hello from the local mock!  "
            if mode == "no_usage":
                result.pop("usage")
            elif mode != "no_cost":
                result["usage"]["cost"] = 0.00001234
            self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())

    def log_message(self, *_):
        pass


class OfflineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), MockHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        self.server.calls = []
        self.server.mode = "ok"

    def clients(self):
        yield "Python", [sys.executable, str(ROOT / "chat.py")]
        yield "TypeScript", ["node", str(ROOT / "dist/chat.js")]

    def run_client(self, cmd, **overrides):
        env = {key: value for key, value in os.environ.items() if not key.startswith(("EASYROUTE_", "OPENAI_")) and key.lower() not in {"http_proxy", "https_proxy", "all_proxy", "no_proxy"}}
        env["NO_PROXY"] = "127.0.0.1,localhost"
        env.update(EASYROUTE_API_KEY=DUMMY_KEY, EASYROUTE_ALLOW_LIVE="NO", EASYROUTE_BASE_URL=f"http://127.0.0.1:{self.server.server_port}/v1")
        env.update(overrides)
        return subprocess.run(cmd, env=env, cwd=ROOT, text=True, capture_output=True, timeout=20)

    def test_success_and_wire_contract(self):
        for name, cmd in self.clients():
            with self.subTest(client=name):
                result = self.run_client(cmd)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "Hello from the local mock!")
                self.assertIn("9 input, 6 output", result.stderr)
                path, auth, body = self.server.calls[-1]
                self.assertEqual(path, "/v1/chat/completions")
                self.assertEqual(auth, "Bearer mock-only")
                self.assertEqual(body["model"], MODEL)
                self.assertEqual(body["max_completion_tokens"], 128)
                if name == "Python":
                    self.assertEqual(body["easyroute"], {"timeout_ms": 25000})
                    self.assertIn("Reported cost (USD): 0.00001234", result.stderr)
                self.assertEqual(body["messages"], [{"role": "user", "content": "Say hello in one short sentence."}])
        self.assertEqual(len(self.server.calls), 2)

    def test_reject_fallback(self):
        self.server.mode = "fallback"
        for name, cmd in self.clients():
            with self.subTest(client=name):
                result = self.run_client(cmd)
                self.assertEqual(result.returncode, 1)
                self.assertIn("Unexpected response model", result.stderr)
                self.assertEqual(result.stdout, "")
        self.assertEqual(len(self.server.calls), 2)

    def test_http_error_without_retries(self):
        self.server.mode = "error"
        for name, cmd in self.clients():
            with self.subTest(client=name):
                result = self.run_client(cmd)
                self.assertEqual(result.returncode, 1)
                self.assertIn("HTTP 429", result.stderr)
                self.assertNotIn(DUMMY_KEY, result.stderr)
                self.assertEqual(result.stdout, "")
        self.assertEqual(len(self.server.calls), 2)

    def test_production_requires_explicit_opt_in_and_real_key(self):
        for name, cmd in self.clients():
            with self.subTest(client=name):
                result = self.run_client(cmd, EASYROUTE_BASE_URL="https://api.easyroute.space/v1")
                self.assertEqual(result.returncode, 2)
                self.assertIn("Metered API", result.stderr)
                result = self.run_client(cmd, EASYROUTE_BASE_URL="https://api.easyroute.space/v1", EASYROUTE_ALLOW_LIVE="YES")
                self.assertEqual(result.returncode, 2)
        self.assertEqual(self.server.calls, [])

    def test_python_fail_closed_and_usage_precedes_validation(self):
        cmd = [sys.executable, str(ROOT / "chat.py")]
        for mode in ("fallback", "length", "content_filter", "tool_calls", "missing", "blank", "no_choices"):
            with self.subTest(mode=mode):
                self.server.mode = mode
                result = self.run_client(cmd)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, "")
                lines = result.stderr.splitlines()
                self.assertIn("Reported usage: 9 input, 6 output tokens", lines[0])
                self.assertEqual(lines[1], "Reported cost (USD): 0.00001234")
        self.assertEqual(len(self.server.calls), 7)

    def test_python_missing_usage_cost_and_trim(self):
        cmd = [sys.executable, str(ROOT / "chat.py")]
        for mode in ("no_usage", "no_cost", "trim"):
            with self.subTest(mode=mode):
                self.server.mode = mode
                result = self.run_client(cmd)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "Hello from the local mock!\n")
                if mode != "trim":
                    self.assertIn("Reported cost (USD): unknown", result.stderr)
                if mode == "no_usage":
                    self.assertIn("Reported usage: unknown", result.stderr)

    def test_standard_estimate(self):
        usage = dict(prompt_tokens=100, cache_read_tokens=20, cache_write_tokens=10, completion_tokens=40)
        rates = dict(input=1, cache_read="0.1", cache_write="1.5", output=2)
        self.assertEqual(estimate_usd(usage, rates), Decimal("0.000167"))
        self.assertIsNone(estimate_usd(None, rates))
        self.assertIsNone(estimate_usd(dict(usage, cache_write_tokens=None), rates))
        self.assertIsNone(estimate_usd(usage, dict(rates, cache_read=None)))
        self.assertEqual(estimate_usd(dict(usage, cache_read_tokens=0, cache_write_tokens=0), {"input":1,"output":2}), Decimal("0.00018"))
        for bad in (dict(usage, prompt_tokens=-1), dict(usage, cache_read_tokens=99), dict(usage, completion_tokens=True)):
            with self.assertRaises(ValueError):
                estimate_usd(bad, rates)
        with self.assertRaises(ValueError):
            estimate_usd(usage, dict(rates, input="-1"))

    def test_no_secret_sent_to_mock_or_unknown_url(self):
        for name, cmd in self.clients():
            with self.subTest(client=name):
                result = self.run_client(cmd, EASYROUTE_API_KEY="fake-non-mock-key")
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("fake-non-mock-key", result.stderr)
                result = self.run_client(cmd, EASYROUTE_BASE_URL="https://example.invalid/v1")
                self.assertEqual(result.returncode, 2)
        self.assertEqual(self.server.calls, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
