const { test } = require("node:test");
const assert = require("node:assert/strict");
const { createHmac } = require("node:crypto");
const { syncEvent, HrAtsGoogleCalendar } = require("../nodes/HrAtsGoogleCalendar.node.js");
const { authorizeRequest } = require("../nodes/HrAtsNotification.node.js");

const iid = "11111111-1111-4111-8111-111111111111";
const delivery = "22222222-2222-4222-8222-222222222222";
const application = "33333333-3333-4333-8333-333333333333";
const credential = { origin: "http://127.0.0.1:8000", webOrigin: "http://localhost:3000",
  token: "atsint_" + "1".repeat(32) + "." + "a".repeat(43),
  calendarId: "calendar@example.invalid", createMeet: true };
const event = { event_id: delivery, event_type: "interview.calendar_changed", interview_id: iid };

function fixture() {
  const state = { interview_id: iid, application_id: application, revision: 1,
    google_event_id: "ats" + iid.replaceAll("-", ""), cancelled: false, round: 1,
    application_path: `/applications/${application}`,
    start: "2026-12-10T02:00:00Z", end: "2026-12-10T03:00:00Z" };
  let remote = null;
  let version = 0;
  const calls = [], receipts = [];
  const transport = {
    ats: async (method, url, body) => {
      assert.ok(url.startsWith(credential.origin + "/api/v1/integrations/calendar/interviews/"));
      if (method === "GET") return structuredClone(state);
      receipts.push(body);
      return { applied: body.revision === state.revision };
    },
    google: async (method, url, body, etag) => {
      calls.push({ method, url, body: structuredClone(body), etag });
      assert.ok(url.startsWith("https://www.googleapis.com/calendar/v3/calendars/"));
      if (method === "GET") return { statusCode: remote ? 200 : 404, body: structuredClone(remote) };
      if (method === "POST") {
        if (remote) return { statusCode: 409 };
        remote = { ...body, hangoutLink: "https://meet.google.com/aaa-bbbb-ccc" };
      } else {
        if (!remote || etag !== remote.etag) return { statusCode: 412 };
        if (method === "DELETE") { remote = null; return { statusCode: 204 }; }
        remote = { ...remote, ...body };
      }
      remote.etag = `"synthetic-${++version}"`;
      return { statusCode: 200, body: structuredClone(remote) };
    },
  };
  return { state, transport, calls, receipts, get remote() { return remote; },
    set remote(value) { remote = value; } };
}

test("create/replay/update/cancel share one ATS-owned event and contain no CV data", async () => {
  const f = fixture();
  assert.deepEqual(await syncEvent(event, credential, f.transport), { received: true, event_id: delivery });
  assert.equal(f.calls.filter(c => c.method === "POST").length, 1);
  assert.equal(f.remote.description, `Xem hồ sơ trong ATS: http://localhost:3000/applications/${application}`);
  assert.equal(f.remote.visibility, "private");
  assert.equal(f.remote.attendees, undefined);
  assert.equal(f.receipts[0].meeting_url, "https://meet.google.com/aaa-bbbb-ccc");
  await syncEvent(event, credential, f.transport);
  assert.equal(f.calls.filter(c => c.method === "POST").length, 1);
  f.state.revision = 2;
  f.state.start = "2026-12-11T02:00:00Z";
  f.state.end = "2026-12-11T03:00:00Z";
  await syncEvent(event, credential, f.transport);
  assert.equal(f.remote.start.dateTime, f.state.start);
  assert.ok(f.calls.find(c => c.method === "PATCH").etag);
  f.state.cancelled = true;
  f.state.revision = 3;
  await syncEvent(event, credential, f.transport);
  await syncEvent(event, credential, f.transport);
  assert.equal(f.remote, null);
  assert.equal(f.calls.filter(c => c.method === "DELETE").length, 1);
  assert.equal(f.receipts.at(-1).meeting_url, null);
});

test("409 create conflict reconciles with the existing deterministic event", async () => {
  const f = fixture();
  await syncEvent(event, credential, f.transport);
  const original = f.transport.google;
  let missing = true;
  f.transport.google = async (...args) => {
    if (missing && args[0] === "GET") { missing = false; return { statusCode: 404 }; }
    return original(...args);
  };
  await syncEvent(event, credential, f.transport);
  assert.equal(f.calls.filter(c => c.method === "POST").length, 2);
  assert.equal(f.remote.id, f.state.google_event_id);
});

test("ETag conflict refreshes state and cannot overwrite the newer interview", async () => {
  const f = fixture();
  await syncEvent(event, credential, f.transport);
  f.state.revision = 2;
  const original = f.transport.google;
  let conflict = true;
  f.transport.google = async (...args) => {
    if (conflict && args[0] === "PATCH") {
      conflict = false;
      f.state.revision = 3;
      f.state.round = 3;
      f.remote.extendedProperties.private.hrAtsRevision = "3";
      f.remote.summary = "Phỏng vấn · Vòng 3";
      return { statusCode: 412 };
    }
    return original(...args);
  };
  await syncEvent(event, credential, f.transport);
  assert.equal(f.remote.summary, "Phỏng vấn · Vòng 3");
  assert.equal(f.receipts.at(-1).revision, 3);
});

test("erasure during Google creation is reconciled before acknowledging delivery", async () => {
  const f = fixture();
  const original = f.transport.ats;
  let erase = true;
  f.transport.ats = async (...args) => {
    if (args[0] === "POST" && erase) {
      erase = false;
      f.state.cancelled = true;
      f.state.revision = 2;
    }
    return original(...args);
  };
  assert.deepEqual(await syncEvent(event, credential, f.transport), { received: true, event_id: delivery });
  assert.equal(f.calls.filter(c => c.method === "POST").length, 1);
  assert.equal(f.calls.filter(c => c.method === "DELETE").length, 1);
  assert.equal(f.remote, null);
  assert.equal(f.receipts.length, 2);
  assert.equal(f.receipts[0].cancelled, false);
  assert.equal(f.receipts[1].cancelled, true);
  assert.equal(f.receipts[1].revision, 2);
});

test("an unrelated Google event is never overwritten", async () => {
  const f = fixture();
  f.remote = { id: f.state.google_event_id, etag: "synthetic", extendedProperties: { private: {} } };
  await assert.rejects(syncEvent(event, credential, f.transport));
  assert.equal(f.calls.filter(c => c.method !== "GET").length, 0);
});

test("provider outage does not acknowledge or leak the request credential", async () => {
  const node = new HrAtsGoogleCalendar();
  const context = { getCredentials: async () => credential, getInputData: () => [{ json: event }],
    helpers: { httpRequest: async () => { throw new Error(credential.token); } } };
  await assert.rejects(node.execute.call(context), error => {
    assert.ok(!error.message.includes(credential.token));
    return error.message.includes("Không thể đồng bộ");
  });
});

test("pending Google Meet is retried without duplicate creation", async () => {
  const f = fixture();
  const original = f.transport.google;
  f.transport.google = async (...args) => {
    const response = await original(...args);
    if (args[0] === "POST") response.body.conferenceData.createRequest.status = { statusCode: "pending" };
    return response;
  };
  await assert.rejects(syncEvent(event, credential, f.transport));
  assert.equal(f.receipts.length, 0);
  await syncEvent(event, credential, f.transport);
  assert.equal(f.calls.filter(c => c.method === "POST").length, 1);
  assert.equal(f.receipts.length, 1);
});

test("unsafe credential origins and invalid state are rejected before Google", async () => {
  for (const origin of ["http://169.254.169.254", "https://user:password@example.invalid", "https://example.invalid/path"]) {
    const f = fixture();
    await assert.rejects(syncEvent(event, { ...credential, origin }, f.transport));
    assert.equal(f.calls.length, 0);
  }
  const f = fixture(); f.state.google_event_id = "unrelated";
  await assert.rejects(syncEvent(event, credential, f.transport));
  assert.equal(f.calls.length, 0);
});

test("calendar webhook requires HMAC, fresh timestamp, and strictly minimal metadata", () => {
  const path = "/webhook/hr-ats/calendar", secret = "synthetic-key-for-tests-only-0123456789";
  const now = Math.floor(Date.now() / 1000), timestamp = String(now);
  const raw = Buffer.from(JSON.stringify({ event_id: delivery, version: 1,
    event_type: event.event_type, data: { interview_id: iid, revision: 1 } }));
  const signature = "v1=" + createHmac("sha256", secret).update(`${timestamp}.${path}.`).update(raw).digest("hex");
  const headers = { "x-hr-ats-timestamp": timestamp, "x-hr-ats-signature": signature };
  assert.deepEqual(authorizeRequest(headers, raw, path, secret, new URL(credential.origin), now), event);
  assert.equal(authorizeRequest(headers, raw, path, secret, new URL(credential.origin), now + 301), null);
  assert.equal(authorizeRequest({ ...headers, "x-hr-ats-signature": "v1=" + "0".repeat(64) }, raw, path, secret, new URL(credential.origin), now), null);
});

test("the n8n transport binds OAuth and conditional writes without following redirects", async () => {
  const f = fixture();
  const context = {
    getCredentials: async (name) => { assert.equal(name, "hrAtsCalendar"); return credential; },
    getInputData: () => [{ json: event }],
    helpers: {
      httpRequest: async (options) => {
        assert.equal(options.headers.Authorization, `Bearer ${credential.token}`);
        assert.equal(options.disableFollowRedirect, true);
        return f.transport.ats(options.method, options.url, options.body);
      },
      httpRequestWithAuthentication: async function (name, options) {
        assert.equal(this, context);
        assert.equal(name, "googleCalendarOAuth2Api");
        assert.equal(options.disableFollowRedirect, true);
        assert.equal(options.returnFullResponse, true);
        assert.equal(options.ignoreHttpStatusErrors, undefined);
        assert.deepEqual(options.qs, options.method === "GET" ? undefined :
          options.method === "DELETE" ? { sendUpdates: "none" } :
          { sendUpdates: "none", conferenceDataVersion: 1 });
        const reply = await f.transport.google(options.method, options.url, options.body, options.headers["If-Match"]);
        if (reply.statusCode >= 400) throw { response: { status: reply.statusCode } };
        return reply;
      },
    },
  };
  const result = await new HrAtsGoogleCalendar().execute.call(context);
  assert.deepEqual(result[0][0].json, { received: true, event_id: delivery });
  f.state.revision = 2;
  await new HrAtsGoogleCalendar().execute.call(context);
  f.state.revision = 3;
  f.state.cancelled = true;
  await new HrAtsGoogleCalendar().execute.call(context);
  assert.equal(f.receipts.length, 3);
  assert.equal(f.remote, null);
});
