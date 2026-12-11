class HrAtsReport {
  name = "hrAtsReport";
  displayName = "HR ATS Approved Reports";
  properties = [
    { displayName: "ATS API Origin", name: "origin", type: "string", default: "", required: true },
    { displayName: "ATS Reports Delivery Token", name: "token", type: "string",
      typeOptions: { password: true }, default: "", required: true },
  ];
}
module.exports = { HrAtsReport };
