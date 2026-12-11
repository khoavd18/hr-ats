class HrAtsZaloOa {
  name = "hrAtsZaloOa";
  displayName = "HR ATS Zalo OA Internal Notify";
  properties = [
    {
      displayName: "Zalo OA Access Token",
      name: "accessToken",
      type: "string",
      typeOptions: { password: true },
      default: "",
      required: true,
    },
    {
      displayName: "HR Recipient Zalo User ID",
      name: "recipientUserId",
      type: "string",
      default: "",
      required: true,
    },
  ];
}

module.exports = { HrAtsZaloOa };
