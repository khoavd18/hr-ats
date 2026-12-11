const test = require("node:test");
const assert = require("node:assert/strict");
const { createHmac } = require("node:crypto");
const fs = require("node:fs");
const http = require("node:http");
const path = require("node:path");

const { authorizeRequest } = require("../nodes/HrAtsNotification.node.js");
const {
  buildReceipt,
  normalizeSnapshot,
  sanitizePublicHttpsUrl,
  syncJobPublication,
} = require("../nodes/HrAtsJobPublishing.node.js");

const WEBHOOK_PATH = "/webhook/hr-ats/job-publishing";
const SECRET = "synthetic-job-publish-key-for-tests-only";
const ORIGIN = new URL("https://ats.example.invalid");
const EVENT_ID = "11111111-1111-4111-8111-111111111111";
const JOB_ID = "22222222-2222-4222-8222-222222222222";

function sign(payload, timestamp = 1700000000, secret = SECRET) {
  const raw = Buffer.from(JSON.stringify(payload), "utf8");
  const sig =
    "v1=" +
    createHmac("sha256", secret)
      .update(`${timestamp}.${WEBHOOK_PATH}.`)
      .update(raw)
      .digest("hex");
  return { raw, headers: { "x-hr-ats-timestamp": String(timestamp), "x-hr-ats-signature": sig } };
}

test("W7 workflow template stays inactive and discards execution payloads", () => {
  const file = path.join(__dirname, "..", "workflows", "job-publishing.json");
  const workflow = JSON.parse(fs.readFileSync(file, "utf8"));
  assert.equal(workflow.active, false);
  assert.equal(workflow.settings.saveDataErrorExecution, "none");
  assert.equal(workflow.settings.saveDataSuccessExecution, "none");
  assert.equal(workflow.settings.saveManualExecutions, false);
  const webhook = workflow.nodes.find((n) => n.name === "Webhook");
  assert.equal(webhook.parameters.path, "hr-ats/job-publishing");
  assert.equal(webhook.parameters.options.rawBody, true);
});

test("authorizeRequest validates HMAC signature and strict W7 event metadata", () => {
  const body = {
    event_id: EVENT_ID,
    event_type: "job.publication_changed",
    version: 1,
    data: { job_id: JOB_ID, channel: "linkedin", revision: 2 },
  };
  const { raw, headers } = sign(body);
  const verified = authorizeRequest(headers, raw, WEBHOOK_PATH, SECRET, ORIGIN, 1700000050);
  assert.deepEqual(verified, {
    event_id: EVENT_ID,
    event_type: "job.publication_changed",
    job_id: JOB_ID,
    channel: "linkedin",
    revision: 2,
  });

  // Reject extra fields (no PII drift), unknown channel, and tampered signature.
  const extra = sign({ ...body, data: { ...body.data, owner_email: "hr@example.invalid" } });
  assert.equal(authorizeRequest(extra.headers, extra.raw, WEBHOOK_PATH, SECRET, ORIGIN, 1700000050), null);

  const badChannel = sign({ ...body, data: { ...body.data, channel: "tiktok" } });
  assert.equal(authorizeRequest(badChannel.headers, badChannel.raw, WEBHOOK_PATH, SECRET, ORIGIN, 1700000050), null);

  const wrongSig = sign(body, 1700000000, "wrong-secret-key-for-negative-test-only");
  assert.equal(authorizeRequest(wrongSig.headers, wrongSig.raw, WEBHOOK_PATH, SECRET, ORIGIN, 1700000050), null);
});

test("normalizeSnapshot strips unexpected internal fields and sanitizePublicHttpsUrl rejects unsafe links", () => {
  const clean = normalizeSnapshot(
    {
      job_id: JOB_ID,
      channel: "facebook",
      revision: 1,
      action: "publish",
      title: "Backend Engineer (Synthetic)",
      description: "Synthetic role description",
      must_have: ["Python"],
      nice_to_have: [],
      location: "TP.HCM",
      employment_type: "full-time",
      headcount: 1,
      deadline: null,
      external_id: null,
      owner_email: "must-strip@example.invalid",
      salary_min: 1000,
    },
    JOB_ID,
    "facebook",
  );
  assert.equal("owner_email" in clean, false);
  assert.equal("salary_min" in clean, false);

  assert.equal(sanitizePublicHttpsUrl("https://careers.example.invalid/jobs/1"), "https://careers.example.invalid/jobs/1");
  assert.equal(sanitizePublicHttpsUrl("http://careers.example.invalid/jobs/1"), null);
  assert.equal(sanitizePublicHttpsUrl("javascript:alert(1)"), null);
  assert.equal(sanitizePublicHttpsUrl("https://127.0.0.1/internal"), null);
  assert.equal(sanitizePublicHttpsUrl("https://sub.localhost/jobs/1"), null);
  assert.equal(sanitizePublicHttpsUrl("https://127.0.0.1\\.example.invalid/jobs/1"), null);
  assert.equal(sanitizePublicHttpsUrl("https://0177.0.0.1/jobs/1"), null);
  assert.equal(sanitizePublicHttpsUrl("https://boards.example.invalid:0/jobs/1"), null);
  assert.equal(sanitizePublicHttpsUrl("https://user:pass@careers.example.invalid/jobs/1"), null);

  const failedReceipt = buildReceipt(EVENT_ID, clean, {
    ok: true,
    external_id: "ext-1",
    external_url: "javascript:alert(1)",
  });
  assert.deepEqual(failedReceipt, {
    delivery_id: EVENT_ID,
    revision: 1,
    status: "failed",
    error_code: "INVALID_EXTERNAL_URL",
  });
});

test("syncJobPublication fetches snapshot, dispatches to channel webhook, and sends receipt", async (t) => {
  let dispatched = null;
  let receivedReceipt = null;
  const server = http.createServer((req, res) => {
    const chunks = [];
    req.on("data", (chunk) => chunks.push(chunk));
    req.on("end", () => {
      const text = Buffer.concat(chunks).toString("utf8");
      if (req.method === "GET" && req.url === `/api/v1/integrations/publications/${JOB_ID}/webhook`) {
        assert.equal(req.headers.authorization, "Bearer synthetic-token");
        res.writeHead(200, { "Content-Type": "application/json" });
        res.end(
          JSON.stringify({
            job_id: JOB_ID,
            channel: "webhook",
            revision: 1,
            action: "publish",
            title: "Synthetic Job",
            description: "Description",
            must_have: ["SQL"],
            nice_to_have: [],
            location: "Ha Noi",
            employment_type: "full-time",
            headcount: 2,
            deadline: "2027-01-01",
            external_id: null,
          }),
        );
        return;
      }
      if (req.method === "POST" && req.url === "/channel-hook") {
        dispatched = JSON.parse(text);
        res.writeHead(200, { "Content-Type": "application/json" });
        res.end(
          JSON.stringify({
            external_id: "post-42",
            external_url: "https://boards.example.invalid/post-42",
          }),
        );
        return;
      }
      if (req.method === "POST" && req.url === `/api/v1/integrations/publications/${JOB_ID}/webhook/receipt`) {
        receivedReceipt = JSON.parse(text);
        res.writeHead(200, { "Content-Type": "application/json" });
        res.end(JSON.stringify({ applied: true }));
        return;
      }
      res.writeHead(404).end();
    });
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  t.after(() => server.close());
  const { port } = server.address();
  const base = `http://127.0.0.1:${port}`;

  const result = await syncJobPublication(
    {
      event_id: EVENT_ID,
      event_type: "job.publication_changed",
      job_id: JOB_ID,
      channel: "webhook",
      revision: 1,
    },
    { origin: base, token: "synthetic-token", webhookUrl: `${base}/channel-hook` },
    { allowLoopbackTarget: true },
  );
  assert.deepEqual(result, { event_id: EVENT_ID, applied: true, status: "published" });
  assert.equal(dispatched.title, "Synthetic Job");
  assert.deepEqual(receivedReceipt, {
    delivery_id: EVENT_ID,
    revision: 1,
    status: "published",
    external_id: "post-42",
    external_url: "https://boards.example.invalid/post-42",
  });
});

test("syncJobPublication refuses non-HTTPS channel targets by default", async () => {
  const fakeFetch = async () => ({
    ok: true,
    json: async () => ({
      job_id: JOB_ID,
      channel: "linkedin",
      revision: 1,
      action: "unpublish",
      title: "Synthetic Job",
      description: "Description",
      must_have: [],
      nice_to_have: [],
      location: null,
      employment_type: null,
      headcount: 1,
      deadline: null,
      external_id: "post-42",
    }),
  });
  await assert.rejects(
    syncJobPublication(
      {
        event_id: EVENT_ID,
        event_type: "job.publication_changed",
        job_id: JOB_ID,
        channel: "linkedin",
        revision: 1,
      },
      {
        origin: "https://ats.example.invalid",
        token: "synthetic-token",
        linkedinUrl: "http://127.0.0.1:9999/ssrf",
      },
      { fetchImpl: fakeFetch },
    ),
    /Invalid integration URL/,
  );
});
