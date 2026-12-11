const ZALO_OA_CS_ENDPOINT = "https://openapi.zalo.me/v3.0/oa/message/cs";
const USER_ID_RE = /^[A-Za-z0-9_-]{4,64}$/;
const MAX_TEXT_LENGTH = 2000;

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
      },
      body: JSON.stringify({
        recipient: { user_id: userId },
        message: { text: text.slice(0, MAX_TEXT_LENGTH) },
      }),
      redirect: "error",
    });
  } catch {
    throw new Error("ZALO_OA_NETWORK_ERROR");
  }
  if (!response.ok) {
    throw new Error(`ZALO_OA_HTTP_${response.status}`);
  }
  let body;
  try {
    body = await response.json();
  } catch {
    throw new Error("ZALO_OA_INVALID_RESPONSE");
  }
  if (!body || body.error !== 0) {
    throw new Error("ZALO_OA_API_REJECTED");
  }
  return {
    event_id: event.event_id,
    sent: true,
    message_id: typeof body.data?.message_id === "string" ? body.data.message_id.slice(0, 128) : null,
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
    const credential = await this.getCredentials("hrAtsZaloOa");
    const results = [];
    for (const [index, item] of this.getInputData().entries()) {
      const output = await sendZaloOaInternalMessage(item.json, credential);
      results.push({ json: output, pairedItem: { item: index } });
    }
    return [results];
  }
}

module.exports = { HrAtsZaloOa, ZALO_OA_CS_ENDPOINT, sendZaloOaInternalMessage };
