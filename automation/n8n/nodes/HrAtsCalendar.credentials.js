class HrAtsCalendar {
  name = "hrAtsCalendar";
  displayName = "HR ATS Calendar Service";
  properties = [
    { displayName: "ATS API Origin", name: "origin", type: "string", default: "", required: true },
    { displayName: "ATS Web Origin (optional)", name: "webOrigin", type: "string", default: "" },
    { displayName: "ATS Calendar Service Token", name: "token", type: "string",
      typeOptions: { password: true }, default: "", required: true },
    { displayName: "Google Calendar ID", name: "calendarId", type: "string",
      default: "", required: true },
    { displayName: "Create Google Meet", name: "createMeet", type: "boolean", default: false },
  ];
}
module.exports = { HrAtsCalendar };
