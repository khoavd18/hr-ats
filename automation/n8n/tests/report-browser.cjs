// Test-only transport for the production approved-report algorithm, loopback only.
const { sendApprovedReport } = require("../nodes/HrAtsApprovedReport.node.js");
let input = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", chunk => input += chunk);
process.stdin.on("end", async () => {
  try {
    const { event, credential, telegramOrigin } = JSON.parse(input);
    const fake = new URL(telegramOrigin), ats = new URL(credential.origin);
    if (fake.protocol !== "http:" || fake.hostname !== "127.0.0.1" ||
      ats.protocol !== "http:" || ats.hostname !== "127.0.0.1") throw new Error();
    const transport = {
      ats: async (url, body) => {
        if (!url.startsWith(ats.origin + "/api/v1/integrations/reports/")) throw new Error();
        const response = await fetch(url, { method: "POST", redirect: "error",
          headers: { Authorization: `Bearer ${credential.token}`, "Content-Type": "application/json" },
          body: JSON.stringify(body) });
        if (!response.ok) throw new Error();
        return response.json();
      },
      telegram: async text => {
        const response = await fetch(fake.origin + "/botsynthetic-report/sendMessage", {
          method: "POST", redirect: "error", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ chat_id: "999", text }),
        });
        return { statusCode: response.status, body: await response.json() };
      },
    };
    const output = await sendApprovedReport({ event_id: event.event_id, event_type: event.event_type,
      report_id: event.data.report_id, revision: event.data.revision }, credential, transport);
    process.stdout.write(JSON.stringify(output));
  } catch { process.stderr.write("Synthetic approved report delivery failed\n"); process.exitCode = 1; }
});
