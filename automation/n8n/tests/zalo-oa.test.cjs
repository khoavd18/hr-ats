const test = require("node:test");
const assert = require("node:assert/strict");
const { createHmac } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

const { authorizeRequest } = require("../nodes/HrAtsNotification.node.js");
const { ZALO_OA_CS_ENDPOINT, sendZaloOaInternalMessage } = require("../nodes/HrAtsZaloOa.node.js");

const SECRET = "synthetic-zalo-oa-signing-key-for-tests-only";
const ORIGIN = new URL("https://ats.example.invalid");
const EVENT_ID = "55555555-5555-4555-8555-555555555555";
const APP_ID = "66666666-6666-4666-8666-666666666666";

function sign(webhookPath, payload, timestamp = 1700000000) {
  const raw = Buffer.from(JSON.stringify(payload), "utf8");
  const sig =
    "v1=" +
    createHmac("sha256", SECRET)
      .update(`${timestamp}.${webhookPath}.`)
      .update(raw)
      .digest("hex");
  return { raw, headers: { "x-hr-ats-timestamp": String(timestamp), "x-hr-ats-signature": sig } };
}

test("Zalo OA workflow template stays inactive and discards execution history", () => {
  const file = path.join(__dirname, "..", "workflows", "zalo-oa-notify.json");
  const workflow = JSON.parse(fs.readFileSync(file, "utf8"));
  assert.equal(workflow.active, false);
  assert.equal(workflow.settings.saveDataErrorExecution, "none");
  assert.equal(workflow.settings.saveDataSuccessExecution, "none");
  assert.equal(workflow.settings.saveManualExecutions, false);
});

test("reuses HMAC-verified zero-PII internal alerts and posts to pinned Zalo OA endpoint", async () => {
  const samples = [
    ["/webhook/hr-ats/cv-scored", { event_type: "cv.scored", data: { application_id: APP_ID, ai_level: "high" } }],
    ["/webhook/hr-ats/pipeline", { event_type: "application.stage_changed", data: { application_id: APP_ID, stage: "interview" } }],
    ["/webhook/hr-ats/pipeline", { event_type: "interview.scheduled", data: { application_id: APP_ID, scheduled_epoch: 1767225600 } }],
    ["/webhook/hr-ats/pipeline", { event_type: "interview.cancelled", data: { application_id: APP_ID, scheduled_epoch: 1767225600 } }],
    ["/webhook/hr-ats/overdue", { event_type: "task.overdue", data: { overdue_count: 3 } }],
  ];
  for (const [webhookPath, body] of samples) {
    const { raw, headers } = sign(webhookPath, { event_id: EVENT_ID, version: 1, ...body });
    const verified = authorizeRequest(headers, raw, webhookPath, SECRET, ORIGIN, 1700000020);
    assert.ok(verified, `Expected valid event for ${body.event_type}`);
    let seen = null;
    const out = await sendZaloOaInternalMessage(
      verified,
      { accessToken: "SECRET_OA_TOKEN", recipientUserId: "hr_user_001" },
      {
        fetchImpl: async (url, init) => {
          seen = { url, init };
          return { ok: true, json: async () => ({ error: 0, data: { message_id: "zm-1" } }) };
        },
      },
    );
    assert.equal(seen.url, ZALO_OA_CS_ENDPOINT);
    assert.equal(seen.init.redirect, "error");
    assert.equal(seen.init.headers.access_token, "SECRET_OA_TOKEN");
    assert.equal(out.sent, true);
    if (body.event_type !== "task.overdue") {
      assert.match(JSON.parse(seen.init.body).message.text, new RegExp(`/applications/${APP_ID}`));
    }
  }
});

test("rejects unsafe recipient ID and hides access token on provider error", async () => {
  await assert.rejects(
    sendZaloOaInternalMessage(
      { event_id: EVENT_ID, message: "Alert" },
      { accessToken: "SECRET_OA_TOKEN", recipientUserId: "../bad user" },
    ),
    /ZALO_OA_INVALID_RECIPIENT/,
  );

  await assert.rejects(
    sendZaloOaInternalMessage(
      { event_id: EVENT_ID, message: "Alert" },
      { accessToken: "SECRET_OA_TOKEN", recipientUserId: "hr_user_001" },
      {
        fetchImpl: async () => {
          throw new Error("boom SECRET_OA_TOKEN");
        },
      },
    ),
    (err) => err.message === "ZALO_OA_NETWORK_ERROR" && !err.message.includes("SECRET_OA_TOKEN"),
  );
});
