const { test } = require("node:test");
const assert = require("node:assert/strict");
const { createHmac } = require("node:crypto");
const { sendApprovedReport, HrAtsApprovedReport } = require("../nodes/HrAtsApprovedReport.node.js");
const { authorizeRequest } = require("../nodes/HrAtsNotification.node.js");

const rid = "11111111-1111-4111-8111-111111111111";
const eid = "22222222-2222-4222-8222-222222222222";
const event = { event_id: eid, event_type: "report.approved", report_id: rid, revision: 2 };
const credential = { origin: "http://127.0.0.1:8000",
  token: "atsint_" + "1".repeat(32) + "." + "a".repeat(43) };

function fixture() {
  let state = "queued";
  const sent = [], receipts = [];
  const transport = {
    ats: async (url, body) => {
      assert.ok(url.startsWith(credential.origin + "/api/v1/integrations/reports/" + rid));
      assert.equal(body.delivery_id, eid); assert.equal(body.revision, 2);
      if (url.endsWith("/claim")) {
        if (state === "sent") return { send: false, delivered: true, revision: 2 };
        if (state !== "queued") return { send: false, delivered: false, revision: 2 };
        state = "sending";
        return { send: true, delivered: false, revision: 2,
          message: "Báo cáo tuyển dụng\nCV mới: 2\nNhận xét đã được quản lý duyệt." };
      }
      assert.ok(url.endsWith("/receipt"));
      receipts.push(body);
      state = body.outcome;
      return { applied: true };
    },
    telegram: async (text) => {
      sent.push(text);
      return { statusCode: 200, body: { ok: true, result: { message_id: 42 } } };
    },
  };
  return { transport, sent, receipts, set state(value) { state = value; } };
}

test("only an approved claim sends; replay acknowledges without a second message", async () => {
  const f = fixture();
  for (let i = 0; i < 2; i++) assert.deepEqual(await sendApprovedReport(event, credential, f.transport),
    { received: true, event_id: eid });
  assert.equal(f.sent.length, 1);
  assert.ok(f.sent[0].includes("quản lý duyệt"));
  assert.equal(f.receipts[0].outcome, "sent");
  assert.equal(f.receipts[0].telegram_message_id, 42);
});

test("a concurrent or uncertain claim never sends", async () => {
  for (const state of ["sending", "uncertain", "failed"]) {
    const f = fixture(); f.state = state;
    await assert.rejects(sendApprovedReport(event, credential, f.transport));
    assert.equal(f.sent.length, 0);
  }
});

test("known rejection records failed and refuses ACK", async () => {
  const f = fixture();
  f.transport.telegram = async () => ({ statusCode: 403, body: { ok: false } });
  await assert.rejects(sendApprovedReport(event, credential, f.transport));
  assert.equal(f.receipts[0].outcome, "failed");
  await assert.rejects(sendApprovedReport(event, credential, f.transport));
  assert.equal(f.receipts.length, 1);
});

test("transport timeout records uncertain; automatic replay cannot duplicate", async () => {
  const f = fixture(); let calls = 0;
  f.transport.telegram = async () => { calls++; throw new Error("synthetic timeout"); };
  await assert.rejects(sendApprovedReport(event, credential, f.transport));
  await assert.rejects(sendApprovedReport(event, credential, f.transport));
  assert.equal(calls, 1);
  assert.equal(f.receipts[0].outcome, "uncertain");
});

test("invalid provider success or missing receipt cannot be reported as delivered", async () => {
  const f = fixture();
  f.transport.telegram = async () => ({ statusCode: 200, body: { ok: true, result: {} } });
  await assert.rejects(sendApprovedReport(event, credential, f.transport));
  assert.equal(f.receipts[0].outcome, "uncertain");
  const g = fixture(), original = g.transport.ats;
  g.transport.ats = async (url, body) => url.endsWith("/receipt") ? { applied: false } : original(url, body);
  await assert.rejects(sendApprovedReport(event, credential, g.transport));
  assert.equal(g.sent.length, 1);
  await assert.rejects(sendApprovedReport(event, credential, g.transport));
  assert.equal(g.sent.length, 1);
});

test("unsigned/legacy reports and extra body fields are rejected", () => {
  const path = "/webhook/hr-ats/daily-report", secret = "synthetic-reports-key-for-tests-only";
  const now = Math.floor(Date.now() / 1000), timestamp = String(now);
  function request(type, data) {
    const raw = Buffer.from(JSON.stringify({ version: 1, event_id: eid, event_type: type, data }));
    const sig = "v1=" + createHmac("sha256", secret).update(`${timestamp}.${path}.`).update(raw).digest("hex");
    return authorizeRequest({ "x-hr-ats-timestamp": timestamp, "x-hr-ats-signature": sig },
      raw, path, secret, new URL(credential.origin), now);
  }
  assert.deepEqual(request("report.approved", { report_id: rid, revision: 2 }), event);
  assert.equal(request("report.approved", { report_id: rid, revision: 2, text: "unapproved" }), null);
  assert.equal(request("report.daily_ready", { report_date: "2026-12-10", new_cvs: 1, interviews: 0, placements: 0 }), null);
});

test("invalid references and unsafe origins never call the transport", async () => {
  for (const origin of ["http://169.254.169.254", "https://user:pass@example.invalid", "https://example.invalid/path"]) {
    let called = false;
    await assert.rejects(sendApprovedReport(event, { ...credential, origin }, {
      ats: () => { called = true; },
    }));
    assert.equal(called, false);
  }
  assert.deepEqual(await sendApprovedReport({ event_id: eid, event_type: "integration.test" }, {}, {}),
    { received: true, event_id: eid });
});

test("n8n factory uses fixed Telegram host, no redirects/parse mode, and hides errors", async () => {
  const f = fixture();
  const node = new HrAtsApprovedReport();
  const context = {
    getCredentials: async name => name === "hrAtsReport" ? credential : { accessToken: "synthetic-bot", baseUrl: "http://127.0.0.1:9999" },
    getNodeParameter: () => "999",
    getInputData: () => [{ json: event }],
    helpers: { httpRequest: async options => {
      assert.equal(options.disableFollowRedirect, true);
      if (options.headers?.Authorization) return f.transport.ats(options.url, options.body);
      assert.equal(options.url, "http://127.0.0.1:9999/botsynthetic-bot/sendMessage");
      assert.equal(options.body.chat_id, "999");
      assert.equal(options.body.parse_mode, undefined);
      return f.transport.telegram(options.body.text);
    } },
  };
  assert.equal((await node.execute.call(context))[0][0].json.received, true);
  context.helpers.httpRequest = async () => { throw new Error(credential.token); };
  await assert.rejects(node.execute.call(context), error => !error.message.includes(credential.token));
});
