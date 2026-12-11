// A fixed workflow. Neither CV text nor free-form interview fields enter Google.
const idPattern = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const meetingPattern = /^https:\/\/meet\.google\.com\/[a-z]{3}-[a-z]{4}-[a-z]{3}$/;
const failure = () => new Error("Không thể đồng bộ Google Calendar. Kiểm tra cấu hình và gửi lại.");

function validateCredential(credential) {
  const origin = new URL(credential.origin);
  const web = new URL(credential.webOrigin || credential.origin);
  if (
    (origin.protocol !== "https:" && !(origin.protocol === "http:" &&
      ["localhost", "127.0.0.1", "[::1]"].includes(origin.hostname))) ||
    origin.username || origin.password || origin.href !== origin.origin + "/" ||
    (web.protocol !== "https:" && !(web.protocol === "http:" &&
      ["localhost", "127.0.0.1", "[::1]"].includes(web.hostname))) ||
    web.username || web.password || web.href !== web.origin + "/" ||
    typeof credential.token !== "string" || !/^atsint_[a-f0-9]{32}\.[a-zA-Z0-9_-]{43}$/.test(credential.token) ||
    typeof credential.calendarId !== "string" || !credential.calendarId.trim() ||
    credential.calendarId.length > 254
  ) throw failure();
  return origin.origin;
}

async function syncEvent(event, credential, transport) {
  if (!idPattern.test(event.event_id)) throw failure();
  if (event.event_type === "integration.test") return { received: true, event_id: event.event_id };
  if (event.event_type !== "interview.calendar_changed" || !idPattern.test(event.interview_id)) {
    throw failure();
  }
  const origin = validateCredential(credential);
  const webOrigin = new URL(credential.webOrigin || credential.origin).origin;
  const atsPath = `${origin}/api/v1/integrations/calendar/interviews/${event.interview_id}`;
  const calendarPath = `https://www.googleapis.com/calendar/v3/calendars/${encodeURIComponent(credential.calendarId)}/events`;
  for (let attempt = 0; attempt < 4; attempt++) {
    // Fetch current state on every conflict; never apply an old webhook snapshot.
    const state = await transport.ats("GET", atsPath);
    if (
      state.interview_id !== event.interview_id || !idPattern.test(state.application_id) ||
      state.google_event_id !== "ats" + event.interview_id.replaceAll("-", "") ||
      !Number.isSafeInteger(state.revision) || state.revision < 1 ||
      !Number.isSafeInteger(state.round) || state.round < 1 ||
      typeof state.cancelled !== "boolean" ||
      state.application_path !== `/applications/${state.application_id}` ||
      !Number.isFinite(Date.parse(state.start)) || !Number.isFinite(Date.parse(state.end)) ||
      Date.parse(state.end) <= Date.parse(state.start)
    ) throw failure();
    const eventPath = `${calendarPath}/${state.google_event_id}`;
    const existing = await transport.google("GET", eventPath);
    let remote = existing.body;
    let written;
    if ([404, 410].includes(existing.statusCode)) {
      if (state.cancelled) {
        written = { statusCode: 204, body: {} };
      } else {
        const body = calendarBody(state, webOrigin);
        body.id = state.google_event_id;
        if (credential.createMeet) body.conferenceData = {
          createRequest: { requestId: state.google_event_id,
            conferenceSolutionKey: { type: "hangoutsMeet" } },
        };
        written = await transport.google("POST", calendarPath, body);
        if (written.statusCode === 409) continue;
      }
    } else if (existing.statusCode === 200) {
      const metadata = remote.extendedProperties?.private;
      if (remote.id !== state.google_event_id || !remote.etag ||
        metadata?.hrAtsInterviewId !== event.interview_id ||
        !/^[1-9][0-9]{0,9}$/.test(metadata?.hrAtsRevision ?? "")) throw failure();
      if (Number(metadata.hrAtsRevision) > state.revision) continue;
      if (state.cancelled) {
        written = await transport.google("DELETE", eventPath, undefined, remote.etag);
        if ([404, 410].includes(written.statusCode)) written = { statusCode: 204, body: {} };
      } else if (Number(metadata.hrAtsRevision) === state.revision) {
        written = existing;
      } else {
        written = await transport.google("PATCH", eventPath, calendarBody(state, webOrigin), remote.etag);
      }
      if (written.statusCode === 412) continue;
    } else throw failure();
    if (written.statusCode < 200 || written.statusCode >= 300) throw failure();
    remote = written.body || {};
    // Meet creation may be asynchronous. Retry safely using the same event/request ID.
    if (!state.cancelled && credential.createMeet &&
      remote.conferenceData?.createRequest?.status?.statusCode === "pending") throw failure();
    const meeting = typeof remote.hangoutLink === "string" && meetingPattern.test(remote.hangoutLink)
      ? remote.hangoutLink : null;
    const receipt = await transport.ats("POST", `${atsPath}/receipt`, {
      delivery_id: event.event_id, revision: state.revision,
      google_event_id: state.google_event_id, cancelled: state.cancelled,
      meeting_url: state.cancelled ? null : meeting,
    });
    // Rescheduling/erasure may commit while Google is writing. Reconcile before ACK.
    if (receipt?.applied !== true) continue;
    return { received: true, event_id: event.event_id };
  }
  throw failure();
}

function calendarBody(state, origin) {
  return {
    summary: `Phỏng vấn · Vòng ${state.round}`,
    description: `Xem hồ sơ trong ATS: ${origin}${state.application_path}`,
    start: { dateTime: state.start, timeZone: "Asia/Ho_Chi_Minh" },
    end: { dateTime: state.end, timeZone: "Asia/Ho_Chi_Minh" },
    visibility: "private",
    extendedProperties: { private: {
      hrAtsInterviewId: state.interview_id, hrAtsRevision: String(state.revision),
    } },
  };
}

class HrAtsGoogleCalendar {
  description = {
    displayName: "Sync HR ATS Google Calendar", name: "hrAtsGoogleCalendar",
    group: ["transform"], version: 1,
    description: "Synchronize ATS-owned interviews without candidate personal data",
    defaults: { name: "Sync HR ATS Google Calendar" }, inputs: ["main"], outputs: ["main"],
    credentials: [
      { name: "hrAtsCalendar", required: true },
      { name: "googleCalendarOAuth2Api", required: true },
    ],
    properties: [],
  };

  async execute() {
    try {
      const credential = await this.getCredentials("hrAtsCalendar");
      const transport = {
        ats: async (method, url, body) => this.helpers.httpRequest({
          method, url, body, json: true, timeout: 10000, disableFollowRedirect: true,
          headers: { Authorization: `Bearer ${credential.token}` },
        }),
        google: async (method, url, body, etag) => {
          try {
            return await this.helpers.httpRequestWithAuthentication.call(
              this, "googleCalendarOAuth2Api", {
                method, url, body, json: true, timeout: 10000, disableFollowRedirect: true,
                returnFullResponse: true,
                qs: method === "GET" ? undefined : method === "DELETE"
                  ? { sendUpdates: "none" } : { sendUpdates: "none", conferenceDataVersion: 1 },
                headers: etag ? { "If-Match": etag } : {},
              },
            );
          } catch (error) {
            // Keep 401 throwing inside n8n's OAuth helper so it can refresh tokens.
            // Normalize only the expected upsert/conditional-write responses.
            const status = Number(error?.httpCode || error?.statusCode || error?.response?.status);
            if ([404, 409, 410, 412].includes(status)) return { statusCode: status, body: {} };
            throw error;
          }
        },
      };
      const output = [];
      for (const [index, item] of this.getInputData().entries()) {
        output.push({ json: await syncEvent(item.json, credential, transport),
          pairedItem: { item: index } });
      }
      return [output];
    } catch {
      // n8n errors can otherwise echo HTTP headers, tokens and response bodies.
      throw failure();
    }
  }
}
module.exports = { HrAtsGoogleCalendar, syncEvent, validateCredential };
