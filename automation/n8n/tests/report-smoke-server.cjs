// Loopback-only ATS/Telegram fixtures for the isolated real-n8n W4 smoke.
// No API keys, production records, outgoing requests or provider responses are logged.
const http = require("node:http");

const token = `atsint_${"1".repeat(32)}.${"a".repeat(43)}`;
const reports = new Map();
const events = new Map();
const counters = { claims: 0, receipts: 0, telegram_attempts: 0, telegram_sent: 0 };
let nextMode = "ok";

function reply(res, code, value) {
  res.writeHead(code, { "content-type": "application/json" });
  res.end(JSON.stringify(value));
}

async function body(req) {
  let data = "";
  for await (const chunk of req) {
    data += chunk;
    if (data.length > 16384) throw new Error("Invalid synthetic request");
  }
  return data ? JSON.parse(data) : {};
}

const ats = http.createServer(async (req, res) => {
  try {
    if (req.headers.authorization !== `Bearer ${token}`) return reply(res, 401, {});
    const match = /^\/api\/v1\/integrations\/reports\/([a-f0-9-]{36})\/(claim|receipt)$/.exec(req.url);
    if (req.method !== "POST" || !match) return reply(res, 404, {});
    const input = await body(req), report = reports.get(match[1]), event = events.get(input.delivery_id);
    if (!report?.approved || !event || event.report_id !== match[1] || input.revision !== 1) {
      return reply(res, 409, { error: { code: "REPORT_NOT_APPROVED" } });
    }
    if (match[2] === "claim") {
      counters.claims++;
      if (event.status !== "queued") {
        return reply(res, 200, { send: false, delivered: event.status === "sent", revision: 1 });
      }
      event.status = "sending";
      return reply(res, 200, {
        send: true, delivered: false, revision: 1,
        message: "Báo cáo tuyển dụng giả. CV mới: 2. Định nghĩa KPI: bản nháp. Nhận xét đã duyệt.",
      });
    }
    if (!["sent", "failed", "uncertain"].includes(input.outcome) || event.status !== "sending" ||
      (input.outcome === "sent" && (!Number.isSafeInteger(input.telegram_message_id) || input.telegram_message_id < 1))) {
      return reply(res, 409, { applied: false });
    }
    counters.receipts++;
    event.status = input.outcome;
    return reply(res, 200, { applied: true });
  } catch { return reply(res, 400, {}); }
});

const telegram = http.createServer(async (req, res) => {
  try {
    const input = await body(req);
    if (req.method !== "POST" || req.url !== "/botsynthetic-report/sendMessage" ||
      input.chat_id !== "999" || typeof input.text !== "string" || !input.text.includes("đã duyệt")) {
      return reply(res, 400, { ok: false });
    }
    counters.telegram_attempts++;
    const mode = nextMode;
    nextMode = "ok";
    if (mode === "reject") return reply(res, 403, { ok: false, error_code: 403 });
    if (mode === "timeout") {
      // Node's actual 10-second HTTP timeout must produce an uncertain receipt.
      setTimeout(() => { if (!res.destroyed) reply(res, 504, { ok: false }); }, 15000);
      return;
    }
    counters.telegram_sent++;
    return reply(res, 200, { ok: true, result: { message_id: counters.telegram_sent } });
  } catch { return reply(res, 400, { ok: false }); }
});

const control = http.createServer(async (req, res) => {
  try {
    if (req.method === "GET" && req.url === "/stats") {
      return reply(res, 200, { ...counters, statuses: Object.fromEntries(
        [...events].map(([id, event]) => [id, event.status]),
      ) });
    }
    if (req.method === "POST" && req.url === "/configure") {
      const input = await body(req);
      if (!/^[a-f0-9-]{36}$/.test(input.report_id) || !/^[a-f0-9-]{36}$/.test(input.event_id) ||
        !["ok", "reject", "timeout"].includes(input.mode || "ok")) return reply(res, 400, {});
      reports.set(input.report_id, { approved: input.approved === true });
      events.set(input.event_id, { report_id: input.report_id, status: "queued" });
      nextMode = input.mode || "ok";
      return reply(res, 200, { configured: true });
    }
    return reply(res, 404, {});
  } catch { return reply(res, 400, {}); }
});

ats.listen(18001, "127.0.0.1");
telegram.listen(18002, "127.0.0.1");
control.listen(18003, "127.0.0.1");

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => { ats.close(); telegram.close(); control.close(); process.exit(0); });
}
