const { isIP } = require("node:net");

const CHANNELS = new Set(["webhook", "linkedin", "facebook"]);
const ID_RE = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const SERVICE_TOKEN_RE = /^atsint_[a-f0-9]{32}\.[A-Za-z0-9_-]{43}$/;
const ERROR_CODE_RE = /^[A-Z0-9_]{1,64}$/;
const PUBLIC_DOMAIN_RE =
  /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9](?:[a-z0-9-]{0,57}[a-z0-9])?)$/;
const HTTP_TIMEOUT_MS = 10_000;
const MAX_SNAPSHOT_BYTES = 262_144;
const MAX_REPLY_BYTES = 65_536;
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

function isPlainObject(value) {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

function validateAtsOrigin(raw) {
  if (typeof raw !== "string" || !raw || raw.includes("\\") || /[^\x21-\x7e]/.test(raw)) {
    throw new Error("Invalid integration URL");
  }
  let url;
  try {
    url = new URL(raw);
  } catch {
    throw new Error("Invalid integration URL");
  }
  const loopback = ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  if (
    (url.protocol !== "https:" && !(url.protocol === "http:" && loopback)) ||
    url.port === "0" ||
    url.username ||
    url.password ||
    url.href !== url.origin + "/"
  ) {
    throw new Error("Invalid integration URL");
  }
  return url.origin;
}

function sanitizePublicHttpsUrl(value) {
  if (typeof value !== "string" || !value || value.length > 500 || value.includes("\\")) {
    return null;
  }
  if (/[^\x21-\x7e]/.test(value)) return null;
  let parsed;
  try {
    parsed = new URL(value);
  } catch {
    return null;
  }
  const host = parsed.hostname.replace(/^\[|\]$/g, "").replace(/\.$/, "").toLowerCase();
  if (
    parsed.protocol !== "https:" ||
    parsed.port === "0" ||
    parsed.username ||
    parsed.password ||
    !host ||
    host.length > 253 ||
    host === "localhost" ||
    host.endsWith(".localhost") ||
    host.endsWith(".local") ||
    host.endsWith(".internal") ||
    isIP(host) !== 0 ||
    !PUBLIC_DOMAIN_RE.test(host)
  ) {
    return null;
  }
  return parsed.href;
}

function validateChannelTarget(raw, { allowLoopbackTarget = false } = {}) {
  const safe = sanitizePublicHttpsUrl(raw);
  if (safe !== null) return safe;
  if (allowLoopbackTarget && typeof raw === "string" && !raw.includes("\\")) {
    let url;
    try {
      url = new URL(raw);
    } catch {
      throw new Error("Invalid integration URL");
    }
    if (
      url.protocol === "http:" &&
      ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname) &&
      url.port !== "0" &&
      !url.username &&
      !url.password
    ) {
      return url.href;
    }
  }
  throw new Error("Invalid integration URL");
}

async function readBoundedJson(response, maxBytes) {
  if (typeof response.text === "function" && !response.body) {
    const text = await response.text();
    if (Buffer.byteLength(text, "utf8") > maxBytes) {
      throw new Error("RESPONSE_TOO_LARGE");
    }
    return text ? JSON.parse(text) : {};
  }
  if (response.body && typeof response.body.getReader === "function") {
    const reader = response.body.getReader();
    const chunks = [];
    let total = 0;
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const buf = Buffer.from(value);
        total += buf.length;
        if (total > maxBytes) {
          throw new Error("RESPONSE_TOO_LARGE");
        }
        chunks.push(buf);
      }
    } finally {
      reader.releaseLock();
    }
    const text = Buffer.concat(chunks).toString("utf8");
    return text ? JSON.parse(text) : {};
  }
  return response.json();
}

function makeN8nFetch(httpRequest) {
  return async (url, init = {}) => {
    const res = await httpRequest({
      method: init.method || "GET",
      url,
      headers: init.headers,
      body: init.body,
      json: false,
      timeout: HTTP_TIMEOUT_MS,
      disableFollowRedirect: true,
      returnFullResponse: true,
      ignoreHttpStatusErrors: true,
    });
    const status = Number(res.statusCode || 0);
    const rawText = typeof res.body === "string" ? res.body : JSON.stringify(res.body ?? {});
    return {
      ok: status >= 200 && status < 300,
      status,
      text: async () => rawText,
    };
  };
}

function normalizeSnapshot(raw, expectedJobId, expectedChannel) {
  if (!isPlainObject(raw)) {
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
  const atsOrigin = validateAtsOrigin(credential.origin);
  const token = String(credential.token || "");
  if (!token) throw new Error("Missing service token");
  const { event_id: deliveryId, event_type: eventType, job_id: jobId, channel } = event;
  if (
    eventType !== "job.publication_changed" ||
    !ID_RE.test(deliveryId) ||
    !ID_RE.test(jobId) ||
    !CHANNELS.has(channel)
  ) {
    throw new Error("INVALID_EVENT");
  }
  const targetMap = {
    webhook: credential.webhookUrl,
    linkedin: credential.linkedinUrl,
    facebook: credential.facebookUrl,
  };
  let snapResponse;
  try {
    snapResponse = await fetchImpl(
      `${atsOrigin}/api/v1/integrations/publications/${jobId}/${channel}`,
      {
        method: "GET",
        headers: {
          Authorization: `Bearer ${token}`,
          Accept: "application/json",
          "Accept-Encoding": "identity",
        },
        redirect: "error",
        signal: AbortSignal.timeout(HTTP_TIMEOUT_MS),
      },
    );
  } catch {
    throw new Error("SNAPSHOT_NETWORK_ERROR");
  }
  if (!snapResponse.ok) {
    throw new Error(`SNAPSHOT_HTTP_${snapResponse.status}`);
  }
  const snapshot = normalizeSnapshot(
    await readBoundedJson(snapResponse, MAX_SNAPSHOT_BYTES),
    jobId,
    channel,
  );
  const rawTarget = String(targetMap[channel] || "").trim();
  let outcome;
  if (!rawTarget) {
    outcome = { ok: false, error_code: "CHANNEL_NOT_CONFIGURED" };
  } else {
    const targetUrl = validateChannelTarget(rawTarget, { allowLoopbackTarget });
    let channelRes;
    try {
      channelRes = await fetchImpl(targetUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          "Accept-Encoding": "identity",
        },
        body: JSON.stringify(snapshot),
        redirect: "error",
        signal: AbortSignal.timeout(HTTP_TIMEOUT_MS),
      });
    } catch {
      channelRes = null;
    }
    if (!channelRes) {
      outcome = { ok: false, error_code: "CHANNEL_NETWORK_ERROR" };
    } else if (!channelRes.ok) {
      outcome = { ok: false, error_code: `CHANNEL_HTTP_${channelRes.status}` };
    } else {
      let body = {};
      try {
        const parsed = await readBoundedJson(channelRes, MAX_REPLY_BYTES);
        body = isPlainObject(parsed) ? parsed : {};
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
  let receiptRes;
  try {
    receiptRes = await fetchImpl(
      `${atsOrigin}/api/v1/integrations/publications/${jobId}/${channel}/receipt`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
          Accept: "application/json",
          "Accept-Encoding": "identity",
        },
        body: JSON.stringify(receipt),
        redirect: "error",
        signal: AbortSignal.timeout(HTTP_TIMEOUT_MS),
      },
    );
  } catch {
    throw new Error("RECEIPT_NETWORK_ERROR");
  }
  if (!receiptRes.ok) {
    throw new Error(`RECEIPT_HTTP_${receiptRes.status}`);
  }
  const ack = await readBoundedJson(receiptRes, MAX_REPLY_BYTES);
  return {
    event_id: deliveryId,
    applied: isPlainObject(ack) && Boolean(ack.applied),
    status: receipt.status,
  };
}

class HrAtsJobPublishing {
  description = {
    displayName: "Sync HR ATS Job Publication",
    name: "hrAtsJobPublishing",
    group: ["transform"],
    version: 1,
    description:
      "Fetch minimal job snapshot, dispatch to configured channel webhook, and post receipt",
    defaults: { name: "Sync HR ATS Job Publication" },
    inputs: ["main"],
    outputs: ["main"],
    credentials: [{ name: "hrAtsJobPublishing", required: true }],
    properties: [],
  };

  async execute() {
    try {
      const credential = await this.getCredentials("hrAtsJobPublishing");
      if (!SERVICE_TOKEN_RE.test(String(credential?.token || ""))) {
        throw new Error("INVALID_SERVICE_TOKEN");
      }
      const fetchImpl = makeN8nFetch(this.helpers.httpRequest.bind(this.helpers));
      const results = [];
      for (const [index, item] of this.getInputData().entries()) {
        const output = await syncJobPublication(item.json, credential, { fetchImpl });
        results.push({ json: output, pairedItem: { item: index } });
      }
      return [results];
    } catch {
      throw new Error("HR ATS job publication failed");
    }
  }
}

module.exports = {
  HrAtsJobPublishing,
  buildReceipt,
  makeN8nFetch,
  normalizeSnapshot,
  sanitizePublicHttpsUrl,
  syncJobPublication,
  validateAtsOrigin,
  validateChannelTarget,
};
