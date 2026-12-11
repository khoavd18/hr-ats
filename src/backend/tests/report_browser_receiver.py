"""Local Telegram fixture; production Node claim/send/receipt with a scoped ATS token."""

import json
import shutil
import subprocess
import sys
from http.server import BaseHTTPRequestHandler
from threading import Lock, Thread

from app.core.config import BACKEND_ROOT
from tests.local_http_server import local_http_server


class FakeReport:
    def __init__(self):
        self.messages: list[str] = []
        self.failed = 0
        self.fail_next = False
        self.credential = None
        self.lock = Lock()

    def __enter__(self):
        fixture = self

        class Telegram(BaseHTTPRequestHandler):
            def reply(self, status, body):
                raw = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                if self.path != "/botsynthetic-report/sendMessage" or length > 16384:
                    return self.reply(400, {"ok": False})
                body = json.loads(self.rfile.read(length))
                if body.get("chat_id") != "999" or not isinstance(body.get("text"), str):
                    return self.reply(400, {"ok": False})
                with fixture.lock:
                    if fixture.fail_next:
                        fixture.fail_next = False
                        fixture.failed += 1
                        return self.reply(403, {"ok": False})
                    fixture.messages.append(body["text"])
                    self.reply(200, {"ok": True, "result": {"message_id": len(fixture.messages)}})

            def log_message(self, *args):
                pass

        self.server = local_http_server(Telegram)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.origin = f"http://127.0.0.1:{self.server.server_port}"
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def configure(self, token):
        self.credential = {"origin": "http://127.0.0.1:8000", "token": token}

    def snapshot(self):
        with self.lock:
            return {
                "sent_count": len(self.messages),
                "last_text": self.messages[-1] if self.messages else None,
                "failed_count": self.failed,
            }

    def deliver(self, event):
        node = shutil.which("node")
        if not node or not self.credential:
            raise RuntimeError("Synthetic report fixture not configured")
        result = subprocess.run(
            [node, str(BACKEND_ROOT.parents[1] / "automation/n8n/tests/report-browser.cjs")],
            input=json.dumps(
                {"event": event, "credential": self.credential, "telegramOrigin": self.origin}
            ),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=25,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        if result.returncode:
            raise RuntimeError("Synthetic report workflow failed")
        return json.loads(result.stdout)
