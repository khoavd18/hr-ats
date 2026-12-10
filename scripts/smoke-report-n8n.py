"""Run W4 on a disposable real n8n instance and loopback-only fake providers.

Run from any directory using src/backend/.venv Python. Docker must already contain
hr-ats-n8n:t45-local. No live container, named volume or credential is inspected.
Only counters and fixed check labels are printed; all fixture credentials are synthetic.
"""

import argparse
import hashlib
import hmac
import json
import secrets
import subprocess
import time
from http.client import HTTPException
from http.cookiejar import CookieJar
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError, URLError
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
WEBHOOK = "/webhook/hr-ats/daily-report"
TOKEN = "atsint_" + "1" * 32 + "." + "a" * 43
LABEL = "hr-ats.report-smoke"


class LocalHTTP:
    """Stdlib cookie session; do not inherit proxy or compression settings."""

    def __init__(self, origin: str):
        self.origin = origin
        self.opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def request(self, method: str, path: str, **kwargs):
        payload = kwargs.get("json")
        raw = kwargs.get("content", json.dumps(payload).encode() if payload is not None else None)
        headers = {"Content-Type": "application/json", **kwargs.get("headers", {})}
        req = Request(self.origin + path, data=raw, headers=headers, method=method)
        try:
            response = self.opener.open(req, timeout=kwargs.get("timeout", 25))
        except HTTPError as error:
            response = error
        with response:
            data = response.read()
            return SimpleNamespace(
                status_code=response.status, content=data, json=lambda: json.loads(data)
            )

    def get(self, path: str, **kwargs):
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs):
        return self.request("POST", path, **kwargs)


def docker(*args: str, stdin: str | None = None) -> str:
    result = subprocess.run(
        ["docker", *args],
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=40,
        check=False,
    )
    if result.returncode:
        # Docker output may include environment or credential data. Never echo it.
        raise RuntimeError("Disposable Docker operation failed")
    return result.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", default="hr-ats-n8n:t45-local")
    parser.add_argument("--port", type=int, default=35679)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Use a nonprivileged localhost port")
    run_id = uuid4().hex
    container = "hr-ats-report-smoke-" + run_id[:12]
    sidecar = container + "-fake"
    network = container + "-net"
    created: list[str] = []
    network_created = False
    stage = "starting disposable containers"
    secret = secrets.token_hex(32)
    origin = f"http://127.0.0.1:{args.port}"

    def cleanup() -> None:
        for name in reversed(created):
            try:
                owner = docker(
                    "inspect", "--format", f'{{{{ index .Config.Labels "{LABEL}" }}}}', name
                )
                if owner == run_id:
                    docker("rm", "-fv", name)
            except (RuntimeError, subprocess.TimeoutExpired):
                pass
        if network_created:
            try:
                owner = docker(
                    "network", "inspect", "--format", f'{{{{ index .Labels "{LABEL}" }}}}', network
                )
                if owner == run_id:
                    docker("network", "rm", network)
            except (RuntimeError, subprocess.TimeoutExpired):
                pass

    def control(path: str, payload: dict | None = None) -> dict:
        # Control is not published: Docker exec reaches only this sidecar's loopback.
        script = (
            "const p=JSON.parse(process.argv[1]);"
            "fetch('http://127.0.0.1:18003'+p.path,p.body===null?{}:"
            "{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(p.body)})"
            ".then(async r=>{if(!r.ok)process.exit(2);"
            "process.stdout.write(JSON.stringify(await r.json()),()=>process.exit(0))})"
            ".catch(()=>process.exit(3));"
        )
        output = docker(
            "exec", sidecar, "node", "-e", script, json.dumps({"path": path, "body": payload})
        )
        return json.loads(output)

    try:
        docker("image", "inspect", args.image, "--format", "{{.Id}}")
        # Use a fresh bridge for Docker Desktop's localhost port forwarding.
        # Every provider origin is a fixed sidecar loopback fixture; n8n's
        # diagnostics/templates/version/license background checks are disabled.
        docker("network", "create", "--label", f"{LABEL}={run_id}", network)
        network_created = True
        environment = {
            "N8N_SECURE_COOKIE": "false",
            "N8N_DIAGNOSTICS_ENABLED": "false",
            "N8N_VERSION_NOTIFICATIONS_ENABLED": "false",
            "N8N_TEMPLATES_ENABLED": "false",
            "N8N_COMMUNITY_PACKAGES_ENABLED": "false",
            "N8N_LICENSE_AUTO_RENEW_ENABLED": "false",
            "N8N_ENCRYPTION_KEY": secrets.token_hex(32),
            "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true",
            "N8N_LOG_LEVEL": "error",
            "N8N_RUNNERS_ENABLED": "false",
        }
        flags = [item for key, value in environment.items() for item in ("-e", f"{key}={value}")]
        docker(
            "run",
            "-d",
            "--name",
            container,
            "--label",
            f"{LABEL}={run_id}",
            "--network",
            network,
            "-p",
            f"127.0.0.1:{args.port}:5678",
            "--tmpfs",
            "/home/node/.n8n:rw,nosuid,size=256m,uid=1000,gid=1000",
            *flags,
            args.image,
        )
        created.append(container)
        fake = ROOT / "automation/n8n/tests/report-smoke-server.cjs"
        docker(
            "run",
            "-d",
            "--name",
            sidecar,
            "--label",
            f"{LABEL}={run_id}",
            "--network",
            f"container:{container}",
            "--entrypoint",
            "node",
            "--mount",
            f"type=bind,source={fake},target=/tmp/report-smoke-server.cjs,readonly",
            args.image,
            "/tmp/report-smoke-server.cjs",
        )
        created.append(sidecar)

        with LocalHTTP(origin) as client:

            def call(path: str, payload: dict | None = None) -> dict:
                response = client.request(
                    "POST" if payload is not None else "GET", path, json=payload
                )
                if response.status_code != 200:
                    raise RuntimeError(f"Disposable n8n API status {response.status_code}")
                try:
                    return response.json()
                except ValueError:
                    if path == "/rest/owner/setup" and not response.content:
                        return {}
                    kind = (
                        "empty"
                        if not response.content
                        else ("html" if response.content.lstrip().startswith(b"<") else "other")
                    )
                    raise RuntimeError(
                        f"Disposable n8n API non-JSON {kind} length {len(response.content)}"
                    ) from None

            deadline = time.monotonic() + 150
            while True:
                try:
                    if client.get("/healthz", timeout=2).status_code == 200 and isinstance(
                        client.get("/rest/settings", timeout=2).json().get("data"), dict
                    ):
                        control("/stats")
                        break
                except (URLError, HTTPException, OSError, ValueError, RuntimeError):
                    pass
                if time.monotonic() > deadline:
                    raise RuntimeError("Disposable n8n startup timed out")
                time.sleep(0.5)

            stage = "setting up synthetic owner and credentials"
            call(
                "/rest/owner/setup",
                {
                    "email": "report-smoke@example.invalid",
                    "firstName": "Synthetic",
                    "lastName": "Report",
                    "password": "Synthetic-Report-" + secrets.token_hex(16) + "!",
                },
            )
            stage = "verifying synthetic owner session"
            call("/rest/projects/personal")

            def credential(name: str, kind: str, data: dict) -> dict:
                nonlocal stage
                stage = "creating synthetic credential " + kind
                item = call("/rest/credentials", {"name": name, "type": kind, "data": data})["data"]
                return {"id": item["id"], "name": name}

            signing = credential(
                "Smoke signing",
                "hrAtsSigningKey",
                {
                    "secret": secret,
                    "origin": "http://127.0.0.1:3000",
                },
            )
            reports = credential(
                "Smoke reports",
                "hrAtsReport",
                {
                    "origin": "http://127.0.0.1:18001",
                    "token": TOKEN,
                },
            )
            telegram = credential(
                "Smoke Telegram",
                "telegramApi",
                {
                    "accessToken": "synthetic-report",
                    "baseUrl": "http://127.0.0.1:18002",
                },
            )
            stage = "importing and publishing one W4 workflow"
            workflow = json.loads(
                (ROOT / "automation/n8n/workflows/daily-report.json").read_text(encoding="utf-8")
            )
            workflow.pop("active", None)
            for node in workflow["nodes"]:
                if node["name"] == "Verify HR ATS Event":
                    node["credentials"] = {"hrAtsSigningKey": signing}
                if node["name"] == "Send Approved HR ATS Report":
                    node["credentials"] = {"hrAtsReport": reports, "telegramApi": telegram}
                    node["parameters"]["chatId"] = "999"
            item = call("/rest/workflows", workflow)["data"]
            call(f"/rest/workflows/{item['id']}/activate", {"versionId": item["versionId"]})
            if call(f"/rest/workflows/{item['id']}")["data"].get("active") is not True:
                raise RuntimeError("Disposable n8n API workflow did not activate")
            print(
                "Imported and published isolated W4; running synthetic delivery checks.", flush=True
            )

            def event(
                *, approved: bool = True, mode: str = "ok", report_id: str | None = None
            ) -> dict:
                reference, event_id = report_id or str(uuid4()), str(uuid4())
                control(
                    "/configure",
                    {
                        "report_id": reference,
                        "event_id": event_id,
                        "approved": approved,
                        "mode": mode,
                    },
                )
                return {
                    "event_id": event_id,
                    "event_type": "report.approved",
                    "version": 1,
                    "data": {"report_id": reference, "revision": 1},
                }

            def post(value: dict, *, ack: bool, invalid: bool = False, stale: bool = False) -> None:
                timestamp = str(int(time.time()) - (301 if stale else 0))
                raw = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                signature = hmac.digest(
                    secret.encode(), f"{timestamp}.{WEBHOOK}.".encode() + raw, hashlib.sha256
                ).hex()
                response = client.post(
                    WEBHOOK,
                    content=raw,
                    headers={
                        "content-type": "application/json",
                        "X-HR-ATS-Timestamp": timestamp,
                        "X-HR-ATS-Signature": "v1=" + ("0" * 64 if invalid else signature),
                    },
                )
                try:
                    answer = response.json()
                except ValueError:
                    answer = None
                received = response.status_code == 200 and answer == {
                    "received": True,
                    "event_id": value["event_id"],
                }
                if received != ack:
                    message = answer.get("message", "") if isinstance(answer, dict) else ""
                    message = (
                        str(message).replace(TOKEN, "[token]").replace(secret, "[signing]")[:180]
                    )
                    raise RuntimeError(
                        f"Disposable n8n API webhook status {response.status_code}; {message}"
                    )

            def verify(
                attempts: int, sent: int, value: dict | None = None, status: str | None = None
            ) -> None:
                state = control("/stats")
                if state["telegram_attempts"] != attempts or state["telegram_sent"] != sent:
                    raise RuntimeError("Synthetic Telegram count mismatch")
                if value and state["statuses"].get(value["event_id"]) != status:
                    raise RuntimeError("Synthetic delivery state mismatch")

            stage = "integration test does not send"
            test = {
                "event_id": str(uuid4()),
                "event_type": "integration.test",
                "version": 1,
                "data": {},
            }
            for attempt in range(40):
                try:
                    post(test, ack=True)
                    break
                except RuntimeError as error:
                    if "webhook status 404" not in str(error) or attempt == 39:
                        raise
                    # Activation registration is asynchronous; integration.test
                    # has no provider side effect and is safe as a readiness probe.
                    time.sleep(0.5)
            verify(0, 0)
            stage = "rejecting invalid signature and timestamp"
            approved = event()
            post(approved, ack=False, invalid=True)
            post(approved, ack=False, stale=True)
            verify(0, 0, approved, "queued")
            stage = "rejecting unapproved report"
            unapproved = event(approved=False)
            post(unapproved, ack=False)
            verify(0, 0, unapproved, "queued")
            stage = "sending approved report and replay"
            post(approved, ack=True)
            verify(1, 1, approved, "sent")
            post(approved, ack=True)
            verify(1, 1, approved, "sent")
            stage = "known failure and explicit new-event retry"
            failed = event(mode="reject")
            post(failed, ack=False)
            verify(2, 1, failed, "failed")
            retried = event(report_id=failed["data"]["report_id"])
            post(retried, ack=True)
            verify(3, 2, retried, "sent")
            stage = "uncertain timeout and replay suppression"
            uncertain = event(mode="timeout")
            post(uncertain, ack=False)
            verify(4, 2, uncertain, "uncertain")
            post(uncertain, ack=False)
            verify(4, 2, uncertain, "uncertain")
            stage = "rejecting legacy automatic report"
            legacy = {
                "event_id": str(uuid4()),
                "event_type": "report.daily_ready",
                "version": 1,
                "data": {
                    "report_date": "2026-12-10",
                    "new_cvs": 2,
                    "interviews": 0,
                    "placements": 0,
                },
            }
            post(legacy, ack=False)
            verify(4, 2)
            print(
                json.dumps(
                    {
                        "status": "ok",
                        "checks": 11,
                        "workflow_count": 1,
                        "telegram_attempts": 4,
                        "telegram_sent": 2,
                        "replay_duplicates": 0,
                        "transport": "host_loopback",
                    }
                ),
                flush=True,
            )
        return 0
    except Exception as error:
        result = {"status": "error", "stage": stage, "error_type": type(error).__name__}
        if isinstance(error, RuntimeError) and str(error).startswith("Disposable n8n API "):
            result["error_code"] = str(error)
        print(
            json.dumps(result),
            flush=True,
        )
        return 1
    finally:
        cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
