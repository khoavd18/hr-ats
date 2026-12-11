// Fetch only a frozen approved report; claim once before the Telegram side effect.
const idPattern = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const failure = () => new Error("Không thể xác nhận gửi báo cáo. Kiểm tra trạng thái gửi trong ATS.");

function validOrigin(value) {
  const origin = new URL(value);
  if ((origin.protocol !== "https:" && !(origin.protocol === "http:" &&
    ["localhost", "127.0.0.1", "[::1]"].includes(origin.hostname))) ||
    origin.username || origin.password || origin.href !== origin.origin + "/") throw failure();
  return origin.origin;
}

async function sendApprovedReport(event, credential, transport) {
  if (!idPattern.test(event.event_id)) throw failure();
  if (event.event_type === "integration.test") return { received: true, event_id: event.event_id };
  if (event.event_type !== "report.approved" || !idPattern.test(event.report_id) ||
    !Number.isSafeInteger(event.revision) || event.revision < 1 ||
    !/^atsint_[a-f0-9]{32}\.[A-Za-z0-9_-]{43}$/.test(credential.token)) throw failure();
  const origin = validOrigin(credential.origin);
  const path = `${origin}/api/v1/integrations/reports/${event.report_id}`;
  const identity = { delivery_id: event.event_id, revision: event.revision };
  const claimed = await transport.ats(`${path}/claim`, identity);
  if (claimed.revision !== event.revision) throw failure();
  if (claimed.send === false && claimed.delivered === true) {
    return { received: true, event_id: event.event_id };
  }
  if (claimed.send !== true || claimed.delivered !== false ||
    typeof claimed.message !== "string" || claimed.message.length < 1 ||
    claimed.message.length > 4096) throw failure();
  const receipt = async (outcome, telegram_message_id) => {
    const result = await transport.ats(`${path}/receipt`, {
      ...identity, outcome, ...(telegram_message_id ? { telegram_message_id } : {}),
    });
    if (result?.applied !== true) throw failure();
  };
  let response;
  try { response = await transport.telegram(claimed.message); }
  catch { await receipt("uncertain"); throw failure(); }
  if (response.statusCode >= 200 && response.statusCode < 300 && response.body?.ok === true &&
    Number.isSafeInteger(response.body.result?.message_id) && response.body.result.message_id > 0) {
    await receipt("sent", response.body.result.message_id);
    return { received: true, event_id: event.event_id };
  }
  await receipt(response.body?.ok === false ||
    (response.statusCode >= 400 && response.statusCode < 500) ? "failed" : "uncertain");
  throw failure();
}

class HrAtsApprovedReport {
  description = {
    displayName: "Send Approved HR ATS Report", name: "hrAtsApprovedReport",
    group: ["transform"], version: 1,
    description: "Deliver only the manager-approved report; no draft or CV data",
    defaults: { name: "Send Approved HR ATS Report" }, inputs: ["main"], outputs: ["main"],
    credentials: [{ name: "hrAtsReport", required: true }, { name: "telegramApi", required: true }],
    properties: [{ displayName: "Telegram Chat ID", name: "chatId", type: "string",
      default: "", required: true }],
  };

  async execute() {
    try {
      const credential = await this.getCredentials("hrAtsReport");
      const result = [];
      for (const [index, item] of this.getInputData().entries()) {
        const transport = {
          ats: async (url, body) => this.helpers.httpRequest({
            method: "POST", url, body, json: true, timeout: 10000, disableFollowRedirect: true,
            headers: { Authorization: `Bearer ${credential.token}` },
          }),
          telegram: async (text) => {
            const bot = await this.getCredentials("telegramApi");
            const base = validOrigin(bot.baseUrl || "https://api.telegram.org");
            const parsed = new URL(base);
            if (parsed.protocol === "https:" && base !== "https://api.telegram.org") throw failure();
            const chat = this.getNodeParameter("chatId", index);
            if (!/^[A-Za-z0-9_:-]{1,250}$/.test(bot.accessToken) ||
              typeof chat !== "string" || !/^(?:-?\d{1,20}|@[A-Za-z0-9_]{5,64})$/.test(chat)) throw failure();
            return this.helpers.httpRequest({
              method: "POST", url: `${base}/bot${bot.accessToken}/sendMessage`,
              body: { chat_id: chat, text, link_preview_options: { is_disabled: true } },
              json: true, timeout: 10000, disableFollowRedirect: true,
              returnFullResponse: true, ignoreHttpStatusErrors: true,
            });
          },
        };
        result.push({ json: await sendApprovedReport(item.json, credential, transport),
          pairedItem: { item: index } });
      }
      return [result];
    } catch { throw failure(); }
  }
}
module.exports = { HrAtsApprovedReport, sendApprovedReport, validOrigin };
