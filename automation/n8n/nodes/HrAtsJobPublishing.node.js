const { isIP } = require("node:net");

const CHANNELS = new Set(["webhook", "linkedin", "facebook"]);
const ID_RE = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const ERROR_CODE_RE = /^[A-Z0-9_]{1,64}$/;
const SNAPSHOT_FIELDS = [
  "job_id",
  "channel",
  "revision",
  "action",
  "title",
  "description",
  "must_have",
  "nice_to_have",
  "location",
  "employment_type",
  "headcount",
  "deadline",
  "external_id",
];

function validateOrigin(raw, { allowLoopback = false } = {}) {
  const url = new URL(raw);
  const loopback = ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  if (
    (url.protocol !== "https:" && !(allowLoopback && url.protocol === "http:" && loopback)) ||
    url.username ||
    url.password ||
    url.search ||
    url.hash
  ) {
    throw new Error("Invalid integration URL");
  }
  return url;
}

function sanitizePublicHttpsUrl(value) {
  if (typeof value !== "string" || !value || value.length > 500) return null;
  if (/[^\x21-\x7e]/.test(value)) return null;
  let parsed;
  try {
    parsed = new URL(value);
  } catch {
    return null;
  }
  const host = parsed.hostname.replace(/\.$/, "").toLowerCase();
  if (
    parsed.protocol !== "https:" ||
    parsed.username ||
    parsed.password ||
    !host ||
    !host.includes(".") ||
    host.endsWith(".local") ||
    host.endsWith(".internal") ||
    isIP(host) !== 0
  ) {
    return null;
  }
  return value;
}

function normalizeSnapshot(raw, expectedJobId, expectedChannel) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    throw new Error("INVALID_SNAPSHOT");
  }
  if (
    raw.job_id !== expectedJobId ||
    !ID_RE.test(raw.job_id) ||
    raw.channel !== expectedChannel ||
    !CHANNELS.has(raw.channel) ||
    !Number.isSafeInteger(raw.revision) ||
    raw.revision < 1 ||
    (raw.action !== "publish" && raw.action !== "unpublish") ||
    typeof raw.title !== "string" ||
    !raw.title.trim()
  ) {
    throw new Error("INVALID_SNAPSHOT");
  }
  const clean = {};
  for (const field of SNAPSHOT_FIELDS) {
    clean[field] = Object.hasOwn(raw, field) ? raw[field] : null;
  }
  clean.must_have = Array.isArray(raw.must_have) ? raw.must_have.map(String) : [];
  clean.nice_to_have = Array.isArray(raw.nice_to_have) ? raw.nice_to_have.map(String) : [];
  return clean;
}

function buildReceipt(deliveryId, snapshot, outcome) {
  const base = { delivery_id: deliveryId, revision: snapshot.revision };
  if (!outcome || !outcome.ok) {
    const code =
      outcome && typeof outcome.error_code === "string" && ERROR_CODE_RE.test(outcome.error_code)
        ? outcome.error_code
        : snapshot.action === "publish"
          ? "PUBLISH_FAILED"
          : "UNPUBLISH_FAILED";
    return { ...base, status: "failed", error_code: code };
  }
  const externalId =
    typeof outcome.external_id === "string" && outcome.external_id.trim()
      ? outcome.external_id.trim().slice(0, 200)
      : snapshot.external_id || null;
  if (snapshot.action === "unpublish") {
    return { ...base, status: "unpublished", ...(externalId ? { external_id: externalId } : {}) };
  }
  const safeUrl = sanitizePublicHttpsUrl(outcome.external_url);
  if (outcome.external_url !== undefined && outcome.external_url !== null && safeUrl === null) {
    return { ...base, status: "failed", error_code: "INVALID_EXTERNAL_URL" };
  }
  return {
    ...base,
    status: "published",
    ...(externalId ? { external_id: externalId } : {}),
    ...(safeUrl ? { external_url: safeUrl } : {}),
  };
}

async function syncJobPublication(event, credential, options = {}) {
  if (event.event_type === "integration.test") {
    return { event_id: event.event_id, skipped: true };
  }
  const { allowLoopbackTarget = false, fetchImpl = fetch } = options;
  const atsOrigin = validateOrigin(credential.origin, { allowLoopback: true }).origin;
  const token = String(credential.token || "");
  if (!token) throw new Error("Missing service token");
  const { event_id: deliveryId, job_id: jobId, channel } = event;
  if (!ID_RE.test(deliveryId) || !ID_RE.test(jobId) || !CHANNELS.has(channel)) {
    throw new Error("INVALID_EVENT");
  }
  const targetMap = {
    webhook: credential.webhookUrl,
    linkedin: credential.linkedinUrl,
    facebook: credential.facebookUrl,
  };
  const snapResponse = await fetchImpl(
    `${atsOrigin}/api/v1/integrations/publications/${jobId}/${channel}`,
    {
      method: "GET",
      headers: { Authorization: `Bearer ${token}`, Accept: "application/json" },
      redirect: "error",
    },
  );
  if (!snapResponse.ok) {
    throw new Error(`SNAPSHOT_HTTP_${snapResponse.status}`);
  }
  const snapshot = normalizeSnapshot(await snapResponse.json(), jobId, channel);
  const rawTarget = String(targetMap[channel] || "").trim();
  let outcome;
  if (!rawTarget) {
    outcome = { ok: false, error_code: "CHANNEL_NOT_CONFIGURED" };
  } else {
    const targetUrl = validateOrigin(rawTarget, { allowLoopback: allowLoopbackTarget }).href;
    const channelRes = await fetchImpl(targetUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(snapshot),
      redirect: "error",
    });
    if (!channelRes.ok) {
      outcome = { ok: false, error_code: `CHANNEL_HTTP_${channelRes.status}` };
    } else {
      let body = {};
      try {
        body = await channelRes.json();
      } catch {
        body = {};
      }
      outcome = {
        ok: true,
        external_id: body.external_id,
        external_url: body.external_url,
      };
    }
  }
  const receipt = buildReceipt(deliveryId, snapshot, outcome);
  const receiptRes = await fetchImpl(
    `${atsOrigin}/api/v1/integrations/publications/${jobId}/${channel}/receipt`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify(receipt),
      redirect: "error",
    },
  );
  if (!receiptRes.ok) {
    throw new Error(`RECEIPT_HTTP_${receiptRes.status}`);
  }
  const ack = await receiptRes.json();
  return { event_id: deliveryId, applied: Boolean(ack.applied), status: receipt.status };
}

class HrAtsJobPublishing {
  description = {
    displayName: "Sync HR ATS Job Publication",
    name: "hrAtsJobPublishing",
    group: ["transform"],
    version: 1,
    description: "Fetch minimal job snapshot, dispatch to configured channel webhook, and post receipt",
    defaults: { name: "Sync HR ATS Job Publication" },
    inputs: ["main"],
    outputs: ["main"],
    credentials: [{ name: "hrAtsJobPublishing", required: true }],
    properties: [],
  };

  async execute() {
    const credential = await this.getCredentials("hrAtsJobPublishing");
    const results = [];
    for (const [index, item] of this.getInputData().entries()) {
      const output = await syncJobPublication(item.json, credential);
      results.push({ json: output, pairedItem: { item: index } });
    }
    return [results];
  }
}

module.exports = {
  HrAtsJobPublishing,
  buildReceipt,
  normalizeSnapshot,
  sanitizePublicHttpsUrl,
  syncJobPublication,
};
