"""Loopback Google HTTP fixture. No credentials or requests leave this computer."""

import copy
import json
import shutil
import subprocess
import sys
from collections import Counter
from http.server import BaseHTTPRequestHandler
from threading import Lock, Thread
from urllib.parse import unquote, urlsplit

from app.core.config import BACKEND_ROOT
from tests.local_http_server import local_http_server


class FakeCalendar:
    def __init__(self):
        self.events = {}
        self.tombstones = set()
        self.counts = Counter()
        self.lock = Lock()
        self.credential = None

    def __enter__(self):
        fixture = self

        class Google(BaseHTTPRequestHandler):
            def reply(self, status, body=None):
                raw = json.dumps(body or {}).encode() if status != 204 else b""
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def handle_event(self):
                path = unquote(urlsplit(self.path).path)
                if not path.startswith("/calendar/v3/calendars/calendar@example.invalid/events"):
                    return self.reply(404)
                length = int(self.headers.get("Content-Length", "0"))
                if length > 16384:
                    return self.reply(413)
                body = json.loads(self.rfile.read(length)) if length else {}
                event_id = body.get("id") if self.command == "POST" else path.rsplit("/", 1)[-1]
                with fixture.lock:
                    current = fixture.events.get(event_id)
                    if self.command == "GET":
                        return self.reply(200 if current else 404, current)
                    if self.command == "POST":
                        if current or event_id in fixture.tombstones:
                            return self.reply(409)
                        current = body
                        if body.get("conferenceData"):
                            current["conferenceData"]["createRequest"]["status"] = {
                                "statusCode": "success"
                            }
                            current["hangoutLink"] = "https://meet.google.com/aaa-bbbb-ccc"
                    else:
                        if current is None:
                            return self.reply(404)
                        if self.headers.get("If-Match") != current.get("etag"):
                            return self.reply(412)
                        if self.command == "DELETE":
                            del fixture.events[event_id]
                            fixture.tombstones.add(event_id)
                            fixture.counts[(event_id, "DELETE")] += 1
                            return self.reply(204)
                        current.update(body)
                    fixture.counts[(event_id, self.command)] += 1
                    current["etag"] = '"synthetic-' + str(sum(fixture.counts.values())) + '"'
                    fixture.events[event_id] = current
                    self.reply(200, current)

            do_GET = handle_event
            do_POST = handle_event
            do_PATCH = handle_event
            do_DELETE = handle_event

            def log_message(self, *args):
                pass

        self.server = local_http_server(Google)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.origin = f"http://127.0.0.1:{self.server.server_port}"
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def configure(self, token):
        self.credential = {
            "origin": "http://127.0.0.1:8000",
            "webOrigin": "http://localhost:3000",
            "token": token,
            "calendarId": "calendar@example.invalid",
            "createMeet": True,
        }

    def deliver(self, event):
        node = shutil.which("node")
        if not node or not self.credential:
            raise RuntimeError("Synthetic calendar fixture is not configured")
        script = BACKEND_ROOT.parents[1] / "automation/n8n/tests/calendar-browser.cjs"
        try:
            result = subprocess.run(
                [node, str(script)],
                input=json.dumps(
                    {"event": event, "credential": self.credential, "googleOrigin": self.origin}
                ),
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=25,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("Synthetic calendar workflow timed out") from None
        if result.returncode != 0:
            raise RuntimeError("Synthetic calendar workflow failed")
        return json.loads(result.stdout)

    def snapshot(self, interview_id):
        event_id = "ats" + interview_id.hex
        with self.lock:
            return {
                "active": event_id in self.events,
                "created": self.counts[(event_id, "POST")],
                "updated": self.counts[(event_id, "PATCH")],
                "deleted": self.counts[(event_id, "DELETE")],
                "event": copy.deepcopy(self.events.get(event_id)),
            }
