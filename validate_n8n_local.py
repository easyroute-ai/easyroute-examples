"""Import the public workflow, then verify local-only execution using self-hosted n8n's Server CLI.

Run: python validate_n8n_local.py /absolute/path/to/n8n
Only an isolated temporary n8n database and a dummy credential are used.
"""
import copy
import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MODEL = "deepseek-v4.1-flash"
LIVE = "https://api.easyroute.space/v1/chat/completions"
MOCK_CREDENTIAL_ID = "ERDemoHeader0001"
MOCK_WORKFLOW_ID = "ERDemoWorkflow01"
DRAFT = "You can find the API documentation at https://easyroute.space/en/docs."
WORKFLOW = Path(__file__).resolve().with_name("easyroute-support-draft.n8n.json")


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append((self.path, self.headers.get("Authorization"), payload))
        if self.path != "/v1/chat/completions" or self.headers.get("Authorization") != "Bearer mock-only":
            self.send_response(401)
            self.end_headers()
            return
        response = {"id":"mock-001","object":"chat.completion","created":1,
                    "model": "other-model" if self.server.mode == "fallback" else MODEL,
                    "choices":[{"index":0,"message":{"role":"assistant","content":DRAFT},"finish_reason":"stop"}],
                    "usage":{"prompt_tokens":50,"completion_tokens":15,"total_tokens":65,"cost":0.00002}}
        mode = self.server.mode
        if mode in ("length", "content_filter", "tool_calls"):
            response["choices"][0]["finish_reason"] = mode
        elif mode == "missing":
            response["choices"][0].pop("finish_reason")
        elif mode == "blank":
            response["choices"][0]["message"]["content"] = "  "
        elif mode == "error":
            response["error"] = {"message":"Simulated API error"}
        elif mode == "no_cost":
            response["usage"].pop("cost")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(response).encode())
    def log_message(self, *_):
        pass


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python validate_n8n_local.py /path/to/n8n")
    cli = str(Path(sys.argv[1]).resolve())
    public = json.loads(WORKFLOW.read_text())
    request = next(n for n in public["nodes"] if n["type"] == "n8n-nodes-base.httpRequest")
    assert request["parameters"]["url"] == LIVE and "credentials" not in request
    assert public["active"] is False
    assert all("credentials" not in n for n in public["nodes"])
    assert all("headerParameters" not in n.get("parameters", {}) for n in public["nodes"])
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.calls = []
    server.mode = "normal"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="easyroute-n8n-validation-") as tmp:
            root = Path(tmp)
            env = {k:v for k,v in os.environ.items() if not k.lower().endswith("_proxy")
                   and not k.startswith(("N8N_", "DB_", "QUEUE_", "OPENAI_", "EASYROUTE_", "EXECUTIONS_"))}
            env.update(N8N_USER_FOLDER=str(root), N8N_DIAGNOSTICS_ENABLED="false",
                       N8N_VERSION_NOTIFICATIONS_ENABLED="false", N8N_PERSONALIZATION_ENABLED="false",
                       N8N_TEMPLATES_ENABLED="false", N8N_LOG_LEVEL="info", NO_PROXY="127.0.0.1,localhost",
                       N8N_RUNNERS_ENABLED="false", N8N_BLOCK_ENV_ACCESS_IN_NODE="true")
            def run(*args):
                result = subprocess.run([cli, *args], env=env, cwd=root, capture_output=True, text=True, timeout=150)
                if result.returncode:
                    print(result.stdout[-4000:], file=sys.stderr); print(result.stderr[-4000:], file=sys.stderr)
                    raise RuntimeError(f"{args[0]} exited {result.returncode}")
                return result.stdout + "\n" + result.stderr
            print("Runtime:", run("--version").strip(), flush=True)
            print("Importing exact published workflow (inactive, no credential).", flush=True)
            imported = run("import:workflow", f"--input={WORKFLOW}")
            print(imported.strip()[-1000:], flush=True)
            assert not server.calls
            run("export:workflow", "--all", f"--output={root/'public-export.json'}")
            exported = json.loads((root/'public-export.json').read_text())
            matches = [entry for entry in exported if entry["name"] == public["name"]]
            assert len(matches) == 1
            for field in ("nodes", "connections", "active"):
                assert matches[0][field] == public[field], f"Different imported {field}"
            print("PASS public template import/export round trip", flush=True)
            credential = [{"id":MOCK_CREDENTIAL_ID,"name":"Isolated dummy Header Auth","type":"httpHeaderAuth","data":{"name":"Authorization","value":"Bearer mock-only"}}]
            (root/"mock-credential.json").write_text(json.dumps(credential))
            run("import:credentials", f"--input={root/'mock-credential.json'}")
            workflow = copy.deepcopy(public)
            workflow["id"] = MOCK_WORKFLOW_ID
            http = next(n for n in workflow["nodes"] if n["type"] == "n8n-nodes-base.httpRequest")
            http["parameters"]["url"] = f"http://127.0.0.1:{server.server_port}/v1/chat/completions"
            http["credentials"] = {"httpHeaderAuth":{"id":MOCK_CREDENTIAL_ID,"name":"Isolated dummy Header Auth"}}
            (root/"mock-workflow.json").write_text(json.dumps([workflow]))
            run("import:workflow", f"--input={root/'mock-workflow.json'}")
            for mode in ("normal", "fallback", "length", "content_filter", "tool_calls", "missing", "blank", "error", "no_cost"):
                server.mode = mode
                raw = run("execute", f"--id={MOCK_WORKFLOW_ID}", "--rawOutput")
                # n8n emits an execution-result JSON object. Ignore console warnings before/after it.
                decoder = json.JSONDecoder()
                data = None
                for i, ch in enumerate(raw):
                    if ch == "{":
                        try:
                            candidate, _ = decoder.raw_decode(raw[i:])
                            if isinstance(candidate, dict) and "data" in candidate and isinstance(candidate["data"],dict) and "resultData" in candidate["data"]:
                                data = candidate; break
                        except json.JSONDecodeError:
                            continue
                assert data, f"Execution result absent: {raw[-2000:]}"
                result_data = data["data"]["resultData"]
                assert not result_data.get("error"), result_data.get("error")
                output = result_data["runData"]["Review draft"][0]["data"]["main"][0][0]["json"]
                ready = mode in ("normal", "no_cost")
                reasons = {"normal":"ok", "fallback":"unexpected_model", "length":"finish_length", "content_filter":"finish_content_filter",
                           "tool_calls":"finish_tool_calls", "missing":"finish_missing", "blank":"empty_content", "error":"api_error", "no_cost":"ok"}
                expected = {"ticket_id":"DEMO-001", "review_status":"draft_ready_for_review" if ready else "manual_review_required",
                            "review_reason":reasons[mode], "response_model":"other-model" if mode == "fallback" else MODEL, "draft":DRAFT if ready else "",
                            "input_tokens":50, "output_tokens":15, "cost_usd":None if mode == "no_cost" else 0.00002}
                assert output == expected, output
                path, auth, payload = server.calls[-1]
                assert path == "/v1/chat/completions" and auth == "Bearer mock-only"
                assert payload["model"] == MODEL and payload["max_completion_tokens"] == 500
                assert payload["reasoning_effort"] == "none" and payload["easyroute"] == {"timeout_ms":25000}
                assert payload["messages"][1]["content"] == "Where can I find your API documentation?\nI am building an automation and need the endpoint and authentication instructions."
                print(f"PASS {mode}: {output}", flush=True)
            assert len(server.calls) == 9, server.calls
            print("PASS: exact workflow import, credential-authenticated requests, all final outputs; 9 local mock calls, no inference.")
    finally:
        server.shutdown(); server.server_close(); thread.join()

if __name__ == "__main__":
    main()
