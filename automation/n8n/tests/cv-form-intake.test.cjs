const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const { submitFormCv, validateFormSubmission } = require("../nodes/HrAtsCvIntake.node.js");

const SAMPLE_PDF = Buffer.from("%PDF-1.4\n%synthetic\n", "ascii");
const VALID_META = {
  consent_accepted: true,
  consent_at: "2026-12-11T10:00:00+07:00",
  consent_version: "privacy-2026-v1",
  consent_note: "Ung vien tich o dong y tren Tally form gia",
  source_form: "tally",
  job_id: "33333333-3333-4333-8333-333333333333",
  idempotency_key: "sub-0001",
};

test("W6 workflow template stays inactive and discards execution data (no CV retained in n8n)", () => {
  const file = path.join(__dirname, "..", "workflows", "cv-form-intake.json");
  const workflow = JSON.parse(fs.readFileSync(file, "utf8"));
  assert.equal(workflow.active, false);
  assert.equal(workflow.settings.saveDataErrorExecution, "none");
  assert.equal(workflow.settings.saveDataSuccessExecution, "none");
  assert.equal(workflow.settings.saveManualExecutions, false);
});

test("validateFormSubmission enforces mandatory consent checkbox, timezone timestamp, version, and note", () => {
  assert.throws(
    () => validateFormSubmission({ ...VALID_META, consent_accepted: false }, SAMPLE_PDF, "cv.pdf"),
    /CONSENT_REQUIRED/,
  );
  assert.throws(
    () =>
      validateFormSubmission(
        { ...VALID_META, consent_at: "2026-12-11T10:00:00" },
        SAMPLE_PDF,
        "cv.pdf",
      ),
    /INVALID_CONSENT_AT/,
  );
  assert.throws(
    () => validateFormSubmission({ ...VALID_META, consent_version: "" }, SAMPLE_PDF, "cv.pdf"),
    /INVALID_CONSENT_VERSION/,
  );
  assert.throws(
    () => validateFormSubmission({ ...VALID_META, consent_note: "   " }, SAMPLE_PDF, "cv.pdf"),
    /INVALID_CONSENT_NOTE/,
  );
  assert.throws(
    () => validateFormSubmission(VALID_META, Buffer.alloc(0), "empty.pdf"),
    /INVALID_FILE_SIZE/,
  );
  const clean = validateFormSubmission(VALID_META, SAMPLE_PDF, "../../nested/synthetic.pdf");
  assert.equal(clean.filename, "synthetic.pdf");
});

test("submitFormCv forwards multipart consent metadata with redirect disabled and Idempotency-Key", async () => {
  let seen = null;
  const fakeFetch = async (url, init) => {
    seen = { url, init };
    return {
      ok: true,
      json: async () => ({
        cv_file_id: "44444444-4444-4444-8444-444444444444",
        status: "pending",
        deduplicated: false,
      }),
    };
  };
  const out = await submitFormCv(
    VALID_META,
    SAMPLE_PDF,
    "synthetic.pdf",
    "application/pdf",
    { origin: "https://ats.example.invalid", token: "synthetic-cv-token" },
    { fetchImpl: fakeFetch },
  );
  assert.deepEqual(out, {
    cv_file_id: "44444444-4444-4444-8444-444444444444",
    status: "pending",
    deduplicated: false,
  });
  assert.equal(seen.url, "https://ats.example.invalid/api/v1/integrations/cv-files");
  assert.equal(seen.init.redirect, "error");
  assert.equal(seen.init.headers.Authorization, "Bearer synthetic-cv-token");
  assert.equal(seen.init.headers["Idempotency-Key"], "sub-0001");
  assert.equal(seen.init.body.get("consent_accepted"), "true");
  assert.equal(seen.init.body.get("consent_version"), "privacy-2026-v1");
  assert.equal(seen.init.body.get("source_form"), "tally");
  assert.equal(seen.init.body.get("job_id"), VALID_META.job_id);
});

test("submitFormCv rejects non-HTTPS non-loopback ATS origin", async () => {
  await assert.rejects(
    submitFormCv(VALID_META, SAMPLE_PDF, "synthetic.pdf", "application/pdf", {
      origin: "http://ats.example.invalid",
      token: "synthetic-cv-token",
    }),
    /INVALID_ATS_ORIGIN/,
  );

  // Operator-pinned credential consentVersion/sourceForm override untrusted submission fields.
  let pinnedForm = null;
  await submitFormCv(
    { ...VALID_META, consent_version: "untrusted-v99", source_form: "spoofed" },
    SAMPLE_PDF,
    "synthetic.pdf",
    "application/pdf",
    {
      origin: "https://ats.example.invalid",
      token: "synthetic-cv-token",
      consentVersion: "approved-v2",
      sourceForm: "tally-official",
    },
    {
      fetchImpl: async (_url, init) => {
        pinnedForm = init.body;
        return {
          ok: true,
          json: async () => ({
            cv_file_id: "44444444-4444-4444-8444-444444444444",
            status: "pending",
            deduplicated: false,
          }),
        };
      },
    },
  );
  assert.equal(pinnedForm.get("consent_version"), "approved-v2");
  assert.equal(pinnedForm.get("source_form"), "tally-official");
});
