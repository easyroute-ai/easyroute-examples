"""Run both released SDKs through the real script, with only localhost and a dummy key."""
import json
import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIVE = "https://api.easyroute.space/v1"
DEFAULT = "deepseek-v4.1-flash"
DRAFT = "Please see https://easyroute.space/en/docs for the API setup instructions."


class MockHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append((self.path, self.headers.get("Authorization"), request))
        if self.path != "/v1/chat/completions" or self.headers.get("Authorization") != "Bearer mock-only":
            self.send_response(401); self.end_headers(); return
        mode = self.server.mode
        if mode == "redirect":
            self.send_response(307); self.send_header("Location", "/blocked"); self.end_headers(); return
        if mode == "http_error":
            response = {"error": {"message": "Mock rate limit", "type": "rate_limit_error", "code": "rate_limit_exceeded"}}
            self.send_response(429)
        else:
            item = {"category": "billing" if mode == "billing" else "technical", "priority": "normal", "needs_specialist": False, "draft": DRAFT}
            response = {"id": "mock-completion", "object": "chat.completion", "created": 1,
                        "model": "different-model" if mode == "mismatch" else request["model"],
                        "choices": [{"index": 0, "message": {"role": "assistant", "content": "not json" if mode == "invalid_json" else json.dumps(item)},
                                     "finish_reason": "length" if mode == "truncated" else "stop"}],
                        "usage": {"prompt_tokens": 30, "completion_tokens": 20, "total_tokens": 50}}
            self.send_response(200)
            if mode == "header_mismatch": self.send_header("X-EasyRoute-Model", "different-model")
        self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps(response).encode())

    def log_message(self, *_):
        pass


class OfflineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), MockHandler)
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True); cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.worker.join()

    def setUp(self):
        self.server.calls = []; self.server.mode = "normal"

    def run_client(self, **changes):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("EASYROUTE_", "OPENAI_", "LANGCHAIN_", "LANGSMITH_")) and not k.lower().endswith("_proxy")}
        env.update(EASYROUTE_API_KEY="mock-only", EASYROUTE_ALLOW_LIVE="NO", EASYROUTE_BASE_URL=f"http://127.0.0.1:{self.server.server_port}/v1", LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false", NO_PROXY="127.0.0.1,localhost")
        env.update(changes)
        return subprocess.run([sys.executable, str(ROOT / "support_review.py")], cwd=ROOT, env=env, text=True, capture_output=True, timeout=30)

    def assert_review(self, mode, reason, code=1):
        self.server.mode = mode
        p = self.run_client()
        self.assertEqual(p.returncode, code, p.stderr)
        result = json.loads(p.stdout)
        self.assertEqual(result["review_status"], "manual_review_required")
        self.assertEqual(result["reason"], reason)
        self.assertEqual(result["draft"], "")
        self.assertEqual(len(self.server.calls), 1)  # no retry or secondary model call

    def test_draft_and_wire_contract_for_both_models(self):
        for model in (DEFAULT, "claude-sonnet-5-6"):
            p = self.run_client(EASYROUTE_MODEL=model)
            self.assertEqual(p.returncode, 0, p.stderr)
            result = json.loads(p.stdout)
            self.assertEqual(result["review_status"], "draft_ready_for_review")
            self.assertEqual(result["draft"], DRAFT)
            self.assertEqual(result["response_model"], model)
            self.assertEqual(result["input_tokens"], 30)
            self.assertEqual(result["output_tokens"], 20)
            path, auth, body = self.server.calls[-1]
            self.assertEqual(path, "/v1/chat/completions"); self.assertEqual(auth, "Bearer mock-only")
            self.assertEqual(body["model"], model)
            self.assertEqual(body.get("max_completion_tokens", body.get("max_tokens")), 250)
            self.assertFalse(body.get("stream", False)); self.assertNotIn("tools", body)
            self.assertEqual(body["messages"][0]["role"], "system")
            self.assertIn("Where is the API documentation?", body["messages"][1]["content"])
        self.assertEqual(len(self.server.calls), 2)

    def test_billing_override(self): self.assert_review("billing", "specialist_review", code=0)
    def test_model_mismatch(self): self.assert_review("mismatch", "model_mismatch")
    def test_header_model_mismatch(self): self.assert_review("header_mismatch", "model_mismatch")
    def test_bad_json(self): self.assert_review("invalid_json", "invalid_response")
    def test_truncated(self): self.assert_review("truncated", "incomplete_response")
    def test_http_error(self): self.assert_review("http_error", "api_error")
    def test_no_redirect(self): self.assert_review("redirect", "api_error")

    def test_ambient_proxy_does_not_forward_request(self):
        p = self.run_client(HTTP_PROXY="http://127.0.0.1:1", ALL_PROXY="socks5://127.0.0.1:1", NO_PROXY="")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(len(self.server.calls), 1)

    def test_block_live_and_unknown_endpoints(self):
        for updates in ({"EASYROUTE_BASE_URL": LIVE}, {"EASYROUTE_BASE_URL": LIVE, "EASYROUTE_ALLOW_LIVE": "YES"},
                        {"EASYROUTE_BASE_URL": "https://example.invalid/v1"}, {"EASYROUTE_API_KEY": "fake-non-mock-key"},
                        {"EASYROUTE_MODEL": "not-a-supported-model"}):
            p = self.run_client(**updates)
            self.assertEqual(p.returncode, 2, p.stderr); self.assertEqual(p.stdout, "")
            self.assertNotIn("fake-non-mock-key", p.stderr)
        self.assertEqual(self.server.calls, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
