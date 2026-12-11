class HrAtsCvIntake {
  name = "hrAtsCvIntake";
  displayName = "HR ATS CV Form Intake Service";
  properties = [
    { displayName: "ATS API Origin", name: "origin", type: "string", default: "", required: true },
    {
      displayName: "ATS CV Upload Token (cv:upload)",
      name: "token",
      type: "string",
      typeOptions: { password: true },
      default: "",
      required: true,
    },
    { displayName: "Consent Policy Version", name: "consentVersion", type: "string", default: "v1", required: true },
    { displayName: "Source Form Name", name: "sourceForm", type: "string", default: "n8n-form" },
  ];
}

module.exports = { HrAtsCvIntake };
