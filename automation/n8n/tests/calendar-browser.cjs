// Test-only transport: run the production workflow algorithm against loopback APIs.
const { syncEvent } = require("../nodes/HrAtsGoogleCalendar.node.js");
let input = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => { input += chunk; });
process.stdin.on("end", async () => {
  try {
    const { event, credential, googleOrigin } = JSON.parse(input);
    const mock = new URL(googleOrigin);
    if (mock.protocol !== "http:" || mock.hostname !== "127.0.0.1") throw new Error();
    const transport = {
      ats: async (method, url, body) => {
        const response = await fetch(url, { method, redirect: "error",
          headers: { Authorization: `Bearer ${credential.token}`, "Content-Type": "application/json" },
          body: body === undefined ? undefined : JSON.stringify(body),
        });
        if (!response.ok) throw new Error();
        return response.json();
      },
      google: async (method, url, body, etag) => {
        const source = new URL(url);
        if (source.origin !== "https://www.googleapis.com") throw new Error();
        const response = await fetch(googleOrigin + source.pathname + "?sendUpdates=none&conferenceDataVersion=1", {
          method, redirect: "error", headers: { "Content-Type": "application/json", ...(etag ? { "If-Match": etag } : {}) },
          body: body === undefined ? undefined : JSON.stringify(body),
        });
        return { statusCode: response.status, body: response.status === 204 ? {} : await response.json() };
      },
    };
    const result = await syncEvent({ event_id: event.event_id, event_type: event.event_type,
      interview_id: event.data.interview_id }, credential, transport);
    process.stdout.write(JSON.stringify(result));
  } catch {
    process.stderr.write("Synthetic calendar workflow failed\n");
    process.exitCode = 1;
  }
});
