const MAX_FILE_BYTES = 10 * 1024 * 1024;
const HTTP_TIMEOUT_MS = 10_000;
const MAX_REPLY_BYTES = 65_536;
const UUID_RE = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i;
const SERVICE_TOKEN_RE = /^atsint_[a-f0-9]{32}\.[A-Za-z0-9_-]{43}$/;
const SAFE_TOKEN_RE = /^[A-Za-z0-9._-]{1,64}$/;

function isPlainObject(value) {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

function validateAtsOrigin(raw) {
  if (typeof raw !== "string" || !raw || raw.includes("\\") || /[^\x21-\x7e]/.test(raw)) {
    throw new Error("INVALID_ATS_ORIGIN");
  }
  let url;
  try {
    url = new URL(raw);
  } catch {
    throw new Error("INVALID_ATS_ORIGIN");
  }
  const loopback = ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  if (
    (url.protocol !== "https:" && !(url.protocol === "http:" && loopback)) ||
    url.port === "0" ||
    url.username ||
    url.password ||
    url.href !== url.origin + "/"
  ) {
    throw new Error("INVALID_ATS_ORIGIN");
  }
  return url.origin;
}

async function readBoundedJson(response, maxBytes) {
  if (typeof response.text === "function" && !response.body) {
    const text = await response.text();
    if (Buffer.byteLength(text, "utf8") > maxBytes) {
      throw new Error("RESPONSE_TOO_LARGE");
    }
    return text ? JSON.parse(text) : null;
  }
  if (response.body && typeof response.body.getReader === "function") {
    const reader = response.body.getReader();
    const chunks = [];
    let total = 0;
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const buf = Buffer.from(value);
        total += buf.length;
        if (total > maxBytes) {
          throw new Error("RESPONSE_TOO_LARGE");
        }
        chunks.push(buf);
      }
    } finally {
      reader.releaseLock();
    }
    const text = Buffer.concat(chunks).toString("utf8");
    return text ? JSON.parse(text) : null;
  }
  return response.json();
}

function makeN8nMultipartFetch(httpRequest) {
  return async (url, init = {}) => {
    const encoded = new Response(init.body);
    const contentType = encoded.headers.get("content-type");
    const rawBuffer = Buffer.from(await encoded.arrayBuffer());
    const res = await httpRequest({
      method: "POST",
      url,
      headers: { ...init.headers, ...(contentType ? { "Content-Type": contentType } : {}) },
      body: rawBuffer,
      json: false,
      timeout: HTTP_TIMEOUT_MS,
      disableFollowRedirect: true,
      returnFullResponse: true,
      ignoreHttpStatusErrors: true,
    });
    const status = Number(res.statusCode || 0);
    const rawText = typeof res.body === "string" ? res.body : JSON.stringify(res.body ?? null);
    return {
      ok: status >= 200 && status < 300,
      status,
      text: async () => rawText,
    };
  };
}

function validateFormSubmission(meta, fileBuffer, filename) {
  if (!isPlainObject(meta)) {
    throw new Error("INVALID_SUBMISSION");
  }
  if (meta.consent_accepted !== true && meta.consent_accepted !== "true") {
    throw new Error("CONSENT_REQUIRED");
  }
  const consentAt = String(meta.consent_at || "").trim();
  if (
    !consentAt ||
    Number.isNaN(Date.parse(consentAt)) ||
    !/(?:Z|[+-]\d{2}:\d{2})$/.test(consentAt)
  ) {
    throw new Error("INVALID_CONSENT_AT");
  }
  const consentVersion = String(meta.consent_version || "").trim();
  const consentNote = String(meta.consent_note || "").trim();
  if (!SAFE_TOKEN_RE.test(consentVersion)) {
    throw new Error("INVALID_CONSENT_VERSION");
  }
  if (!consentNote || consentNote.length > 500 || /[\x00-\x1f\x7f]/.test(consentNote)) {
    throw new Error("INVALID_CONSENT_NOTE");
  }
  const sourceForm = String(meta.source_form || "form").trim() || "form";
  if (!SAFE_TOKEN_RE.test(sourceForm)) {
    throw new Error("INVALID_SOURCE_FORM");
  }
  let jobId = null;
  if (meta.job_id !== undefined && meta.job_id !== null && String(meta.job_id).trim() !== "") {
    jobId = String(meta.job_id).trim();
    if (!UUID_RE.test(jobId)) throw new Error("INVALID_JOB_ID");
  }
  let idempotencyKey = null;
  if (
    meta.idempotency_key !== undefined &&
    meta.idempotency_key !== null &&
    String(meta.idempotency_key).trim() !== ""
  ) {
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

async function submitFormCv(
  meta,
  fileBuffer,
  filename,
  mimeType,
  credential,
  { fetchImpl = fetch } = {},
) {
  const origin = validateAtsOrigin(credential?.origin);
  const token = String(credential?.token || "").trim();
  if (!token) throw new Error("MISSING_TOKEN");
  // Operator-pinned credential metadata takes precedence over untrusted submission fields.
  const pinnedVersion = String(credential?.consentVersion || "").trim();
  const pinnedSource = String(credential?.sourceForm || "").trim();
  const validated = validateFormSubmission(
    {
      ...meta,
      consent_version: pinnedVersion || meta?.consent_version,
      source_form: pinnedSource || meta?.source_form,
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
  const headers = {
    Authorization: `Bearer ${token}`,
    Accept: "application/json",
    "Accept-Encoding": "identity",
  };
  if (validated.idempotency_key) {
    headers["Idempotency-Key"] = validated.idempotency_key;
  }
  let res;
  try {
    res = await fetchImpl(`${origin}/api/v1/integrations/cv-files`, {
      method: "POST",
      headers,
      body: form,
      redirect: "error",
      signal: AbortSignal.timeout(HTTP_TIMEOUT_MS),
    });
  } catch {
    throw new Error("INTAKE_NETWORK_ERROR");
  }
  if (!res.ok) {
    throw new Error(`INTAKE_HTTP_${res.status}`);
  }
  let body;
  try {
    body = await readBoundedJson(res, MAX_REPLY_BYTES);
  } catch {
    throw new Error("INTAKE_INVALID_RESPONSE");
  }
  if (!isPlainObject(body) || typeof body.cv_file_id !== "string") {
    throw new Error("INTAKE_INVALID_RESPONSE");
  }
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
    description:
      "Forward a candidate CV submission with mandatory consent evidence to HR ATS (W6)",
    defaults: { name: "Submit CV Form to HR ATS" },
    inputs: ["main"],
    outputs: ["main"],
    credentials: [{ name: "hrAtsCvIntake", required: true }],
    properties: [
      { displayName: "Binary Property", name: "binaryPropertyName", type: "string", default: "cv" },
    ],
  };

  async execute() {
    try {
      const credential = await this.getCredentials("hrAtsCvIntake");
      if (!SERVICE_TOKEN_RE.test(String(credential?.token || "").trim())) {
        throw new Error("INVALID_SERVICE_TOKEN");
      }
      const fetchImpl = makeN8nMultipartFetch(this.helpers.httpRequest.bind(this.helpers));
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
          { fetchImpl },
        );
        results.push({ json: output, pairedItem: { item: index } });
      }
      return [results];
    } catch {
      throw new Error("HR ATS CV form intake failed");
    }
  }
}

module.exports = {
  HrAtsCvIntake,
  MAX_FILE_BYTES,
  makeN8nMultipartFetch,
  submitFormCv,
  validateAtsOrigin,
  validateFormSubmission,
};
