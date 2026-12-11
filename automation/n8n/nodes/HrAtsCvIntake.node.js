const MAX_FILE_BYTES = 10 * 1024 * 1024;
const UUID_RE = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i;

function validateAtsOrigin(raw) {
  const url = new URL(raw);
  const loopback = ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  if (
    (url.protocol !== "https:" && !(url.protocol === "http:" && loopback)) ||
    url.username ||
    url.password ||
    url.search ||
    url.hash
  ) {
    throw new Error("INVALID_ATS_ORIGIN");
  }
  return url.origin;
}

function validateFormSubmission(meta, fileBuffer, filename) {
  if (!meta || typeof meta !== "object" || Array.isArray(meta)) {
    throw new Error("INVALID_SUBMISSION");
  }
  if (meta.consent_accepted !== true && meta.consent_accepted !== "true") {
    throw new Error("CONSENT_REQUIRED");
  }
  const consentAt = String(meta.consent_at || "").trim();
  if (!consentAt || Number.isNaN(Date.parse(consentAt)) || !/(?:Z|[+-]\d{2}:\d{2})$/.test(consentAt)) {
    throw new Error("INVALID_CONSENT_AT");
  }
  const consentVersion = String(meta.consent_version || "").trim();
  const consentNote = String(meta.consent_note || "").trim();
  if (!consentVersion || consentVersion.length > 64) {
    throw new Error("INVALID_CONSENT_VERSION");
  }
  if (!consentNote || consentNote.length > 500) {
    throw new Error("INVALID_CONSENT_NOTE");
  }
  const sourceForm = String(meta.source_form || "form").trim() || "form";
  if (sourceForm.length > 64) {
    throw new Error("INVALID_SOURCE_FORM");
  }
  let jobId = null;
  if (meta.job_id !== undefined && meta.job_id !== null && String(meta.job_id).trim() !== "") {
    jobId = String(meta.job_id).trim();
    if (!UUID_RE.test(jobId)) throw new Error("INVALID_JOB_ID");
  }
  let idempotencyKey = null;
  if (meta.idempotency_key !== undefined && meta.idempotency_key !== null && String(meta.idempotency_key).trim() !== "") {
    idempotencyKey = String(meta.idempotency_key).trim();
    if (idempotencyKey.length > 128 || /[^\x21-\x7e]/.test(idempotencyKey)) {
      throw new Error("INVALID_IDEMPOTENCY_KEY");
    }
  }
  if (!Buffer.isBuffer(fileBuffer) || fileBuffer.length === 0 || fileBuffer.length > MAX_FILE_BYTES) {
    throw new Error("INVALID_FILE_SIZE");
  }
  return {
    consent_accepted: "true",
    consent_at: consentAt,
    consent_version: consentVersion,
    consent_note: consentNote,
    source_form: sourceForm,
    job_id: jobId,
    idempotency_key: idempotencyKey,
    filename: String(filename || "cv.pdf").split(/[\\/]/).pop() || "cv.pdf",
  };
}

async function submitFormCv(meta, fileBuffer, filename, mimeType, credential, { fetchImpl = fetch } = {}) {
  const origin = validateAtsOrigin(credential.origin);
  const token = String(credential.token || "").trim();
  if (!token) throw new Error("MISSING_TOKEN");
  const validated = validateFormSubmission(
    {
      ...meta,
      consent_version: meta?.consent_version || credential.consentVersion,
      source_form: meta?.source_form || credential.sourceForm,
    },
    fileBuffer,
    filename,
  );
  const form = new FormData();
  form.append(
    "file",
    new Blob([fileBuffer], { type: mimeType || "application/pdf" }),
    validated.filename,
  );
  form.append("consent_accepted", validated.consent_accepted);
  form.append("consent_at", validated.consent_at);
  form.append("consent_version", validated.consent_version);
  form.append("consent_note", validated.consent_note);
  form.append("source_form", validated.source_form);
  if (validated.job_id) form.append("job_id", validated.job_id);
  const headers = { Authorization: `Bearer ${token}`, Accept: "application/json" };
  if (validated.idempotency_key) {
    headers["Idempotency-Key"] = validated.idempotency_key;
  }
  const res = await fetchImpl(`${origin}/api/v1/integrations/cv-files`, {
    method: "POST",
    headers,
    body: form,
    redirect: "error",
  });
  if (!res.ok) {
    throw new Error(`INTAKE_HTTP_${res.status}`);
  }
  const body = await res.json();
  return {
    cv_file_id: body.cv_file_id,
    status: body.status,
    deduplicated: Boolean(body.deduplicated),
  };
}

class HrAtsCvIntake {
  description = {
    displayName: "Submit CV Form to HR ATS",
    name: "hrAtsCvIntake",
    group: ["output"],
    version: 1,
    description: "Forward a candidate CV submission with mandatory consent evidence to HR ATS (W6)",
    defaults: { name: "Submit CV Form to HR ATS" },
    inputs: ["main"],
    outputs: ["main"],
    credentials: [{ name: "hrAtsCvIntake", required: true }],
    properties: [
      { displayName: "Binary Property", name: "binaryPropertyName", type: "string", default: "cv" },
    ],
  };

  async execute() {
    const credential = await this.getCredentials("hrAtsCvIntake");
    const results = [];
    for (const [index, item] of this.getInputData().entries()) {
      const prop = this.getNodeParameter("binaryPropertyName", index);
      const buffer = await this.helpers.getBinaryDataBuffer(index, prop);
      const binaryMeta = item.binary?.[prop] || {};
      const output = await submitFormCv(
        item.json,
        buffer,
        binaryMeta.fileName || "cv.pdf",
        binaryMeta.mimeType || "application/pdf",
        credential,
      );
      results.push({ json: output, pairedItem: { item: index } });
    }
    return [results];
  }
}

module.exports = { HrAtsCvIntake, MAX_FILE_BYTES, submitFormCv, validateFormSubmission };
