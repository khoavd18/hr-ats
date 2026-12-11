class HrAtsJobPublishing {
  name = "hrAtsJobPublishing";
  displayName = "HR ATS Job Publishing Service";
  properties = [
    { displayName: "ATS API Origin", name: "origin", type: "string", default: "", required: true },
    {
      displayName: "ATS Job Publishing Token",
      name: "token",
      type: "string",
      typeOptions: { password: true },
      default: "",
      required: true,
    },
    { displayName: "Webhook Channel URL", name: "webhookUrl", type: "string", default: "" },
    { displayName: "LinkedIn Connector URL", name: "linkedinUrl", type: "string", default: "" },
    { displayName: "Facebook Connector URL", name: "facebookUrl", type: "string", default: "" },
  ];
}

module.exports = { HrAtsJobPublishing };
