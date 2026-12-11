const ZALO_OA_CS_ENDPOINT = "https://openapi.zalo.me/v3.0/oa/message/cs";
const USER_ID_RE = /^[A-Za-z0-9_-]{4,64}$/;
const MAX_TEXT_LENGTH = 2000;
const HTTP_TIMEOUT_MS = 10_000;
const MAX_REPLY_BYTES = 65_536;

async function readBoundedJson(response, maxBytes) {
  if (typeof response.text === "function" && !response.body) {
    const text = await response.text();
    if (Buffer.byteLength(text, "utf8") > maxBytes) {
      throw new Error("RESPONSE_TOO_LARGE");
    }
    return text ? JSON.parse(text) : null;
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
    return text ? JSON.parse(text) : null;
  }
  return response.json();
}

function makeN8nFetch(httpRequest) {
  return async (url, init = {}) => {
    const res = await httpRequest({
      method: "POST",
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
    const rawText = typeof res.body === "string" ? res.body : JSON.stringify(res.body ?? null);
    return {
      ok: status >= 200 && status < 300,
      status,
      text: async () => rawText,
    };
  };
}

async function sendZaloOaInternalMessage(event, credential, { fetchImpl = fetch } = {}) {
  const token = String(credential?.accessToken || "").trim();
  const userId = String(credential?.recipientUserId || "").trim();
  const text = String(event?.message || "").trim();
  if (!token) throw new Error("ZALO_OA_TOKEN_MISSING");
  if (!USER_ID_RE.test(userId)) throw new Error("ZALO_OA_INVALID_RECIPIENT");
  if (!text) throw new Error("ZALO_OA_EMPTY_MESSAGE");

  let response;
  try {
    response = await fetchImpl(ZALO_OA_CS_ENDPOINT, {
      method: "POST",
      headers: {
        access_token: token,
        "Content-Type": "application/json",
        Accept: "application/json",
        "Accept-Encoding": "identity",
      },
      body: JSON.stringify({
        recipient: { user_id: userId },
        message: { text: text.slice(0, MAX_TEXT_LENGTH) },
      }),
      redirect: "error",
      signal: AbortSignal.timeout(HTTP_TIMEOUT_MS),
    });
  } catch {
    throw new Error("ZALO_OA_NETWORK_ERROR");
  }
  if (!response.ok) {
    throw new Error(`ZALO_OA_HTTP_${response.status}`);
  }
  let body;
  try {
    body = await readBoundedJson(response, MAX_REPLY_BYTES);
  } catch {
    throw new Error("ZALO_OA_INVALID_RESPONSE");
  }
  if (!body || typeof body !== "object" || Array.isArray(body) || body.error !== 0) {
    throw new Error("ZALO_OA_API_REJECTED");
  }
  return {
    event_id: event.event_id,
    sent: true,
    message_id:
      typeof body.data?.message_id === "string" ? body.data.message_id.slice(0, 128) : null,
  };
}

class HrAtsZaloOa {
  description = {
    displayName: "Send HR ATS Zalo OA Internal Alert",
    name: "hrAtsZaloOa",
    group: ["output"],
    version: 1,
    description: "Forward a verified, zero-PII HR ATS internal alert to an HR Zalo OA follower",
    defaults: { name: "Send HR ATS Zalo OA Internal Alert" },
    inputs: ["main"],
    outputs: ["main"],
    credentials: [{ name: "hrAtsZaloOa", required: true }],
    properties: [],
  };

  async execute() {
    try {
      const credential = await this.getCredentials("hrAtsZaloOa");
      const fetchImpl = makeN8nFetch(this.helpers.httpRequest.bind(this.helpers));
      const results = [];
      for (const [index, item] of this.getInputData().entries()) {
        const output = await sendZaloOaInternalMessage(item.json, credential, { fetchImpl });
        results.push({ json: output, pairedItem: { item: index } });
      }
      return [results];
    } catch {
      throw new Error("HR ATS Zalo OA alert failed");
    }
  }
}

module.exports = { HrAtsZaloOa, ZALO_OA_CS_ENDPOINT, makeN8nFetch, sendZaloOaInternalMessage };
