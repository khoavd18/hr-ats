import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, test, type Browser, type BrowserContext, type Page } from "@playwright/test";
import { t } from "../src/i18n/vi";

const apiBase = "http://localhost:8000/api/v1";
const adminEmail = "browser-t46-admin@example.invalid";
const defaultPassword = "synthetic-browser-password";

async function allowOnlyLocal(context: BrowserContext) {
  await context.route("**/*", (route) => {
    const url = new URL(route.request().url());
    const host = url.protocol === "blob:" ? new URL(url.pathname).hostname : url.hostname;
    return ["localhost", "127.0.0.1"].includes(host) ? route.continue() : route.abort();
  });
}

async function login(page: Page, email: string, password = defaultPassword) {
  await page.goto("/login");
  await page.getByLabel(t("auth.email"), { exact: true }).fill(email);
  await page.getByLabel(t("auth.password"), { exact: true }).fill(password);
  await page.getByRole("button", { name: t("auth.login"), exact: true }).click();
  await expect(page).toHaveURL("/");
}

async function csrfHeaders(context: BrowserContext) {
  const csrf = (await context.cookies()).find((cookie) => cookie.name === "csrf_token")?.value;
  expect(csrf).toBeTruthy();
  return { "X-CSRF-Token": csrf!, Origin: "http://localhost:3000" };
}

async function checkNoHorizontalOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  );
}

function uniqueDocx(fileName: string, tag: string): Buffer {
  const buffer = readFileSync(resolve(`../ai/var/sample_cvs/${fileName}`));
  const marker = Buffer.from(tag);
  const eocd = buffer.lastIndexOf(Buffer.from([0x50, 0x4b, 0x05, 0x06]));
  const length = buffer.readUInt16LE(eocd + 20);
  const copy = Buffer.concat([buffer.subarray(0, eocd + 22 + length), marker]);
  copy.writeUInt16LE(length + marker.length, eocd + 20);
  return copy;
}

async function openFreshContext(browser: Browser) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await allowOnlyLocal(context);
  const page = await context.newPage();
  return { context, page };
}

test("T46: manages multi-device sessions, admin password reset and fragment reset flow", async ({
  browser,
  page,
  context,
}) => {
  test.setTimeout(120000);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await allowOnlyLocal(context);

  const suffix = Date.now();
  await login(page, adminEmail);

  // Sign in on a second isolated browser context to create a second active session.
  const second = await openFreshContext(browser);
  try {
    await login(second.page, adminEmail);
    await page.getByLabel(t("shell.account")).getByRole("link").click();
    await expect(page).toHaveURL("/account");
    await expect(page.getByText(t("account.currentDevice"), { exact: true })).toBeVisible();
    const revokeButtons = page
      .getByRole("table")
      .getByRole("button", { name: t("account.revokeSession"), exact: true });
    await expect(revokeButtons.first()).toBeVisible();
    await checkNoHorizontalOverflow(page);

    await revokeButtons.first().click();
    await expect
      .poll(async () => (await second.context.request.get(`${apiBase}/auth/me`)).status())
      .toBe(401);
  } finally {
    await second.context.close();
  }

  // Create a synthetic recruiter and test admin password reset revoking the recruiter's session.
  const headers = await csrfHeaders(context);
  const recruiterEmail = `e2e-t46-rec-${suffix}@example.invalid`;
  const created = await context.request.post(`${apiBase}/users`, {
    headers,
    data: {
      email: recruiterEmail,
      full_name: `Nhân sự giả T46 ${suffix}`,
      password: defaultPassword,
      role: "recruiter",
    },
  });
  expect(created.status()).toBe(201);

  const recSession = await openFreshContext(browser);
  const tempPassword = `temp-synthetic-${suffix}`;
  try {
    await login(recSession.page, recruiterEmail);
    await page.goto("/settings");
    const row = page.getByRole("row").filter({ hasText: recruiterEmail });
    await expect(row).toBeVisible();
    await row.getByRole("button", { name: t("users.resetPassword"), exact: true }).click();
    const dialog = page.getByRole("dialog");
    await dialog.locator("#admin_reset_password").fill(tempPassword);
    await dialog.getByLabel(t("auth.confirmPassword"), { exact: true }).fill(tempPassword);
    await dialog.getByRole("button", { name: t("users.resetPassword"), exact: true }).click();
    await expect(dialog).toHaveCount(0);

    await expect
      .poll(async () => (await recSession.context.request.get(`${apiBase}/auth/me`)).status())
      .toBe(401);

    await login(recSession.page, recruiterEmail, tempPassword);
    await recSession.page.getByRole("button", { name: t("shell.logout"), exact: true }).click();
    await expect(recSession.page).toHaveURL("/login");
  } finally {
    await recSession.context.close();
  }

  // Anonymous forgot-password + fragment token stripping on /reset-password.
  const anon = await openFreshContext(browser);
  try {
    await anon.page.goto("/login");
    await anon.page.getByRole("link", { name: t("auth.forgotLink"), exact: true }).click();
    await expect(anon.page).toHaveURL("/forgot-password");
    await anon.page.getByLabel(t("auth.email"), { exact: true }).fill("nobody@example.invalid");
    await anon.page.getByRole("button", { name: t("auth.forgotSubmit"), exact: true }).click();
    await expect(anon.page.getByRole("status")).toContainText(t("auth.forgotSent"));
    await checkNoHorizontalOverflow(anon.page);

    // Invalid fragment token must be stripped immediately from the address bar.
    await anon.page.goto("/reset-password#token=synthetic-invalid-token-value");
    await expect(anon.page).toHaveURL("http://localhost:3000/reset-password");
    await anon.page.locator("#reset-password").fill(`reset-synthetic-${suffix}`);
    await anon.page
      .getByLabel(t("auth.confirmPassword"), { exact: true })
      .fill(`reset-synthetic-${suffix}`);
    await anon.page.getByRole("button", { name: t("auth.resetSubmit"), exact: true }).click();
    await expect(anon.page.getByRole("alert")).toBeVisible();

    // When the local E2E launcher captures outgoing SMTP mail, complete the full #token= reset.
    const outboxFile = process.env.E2E_RESET_OUTBOX_FILE;
    if (outboxFile) {
      await anon.page.goto("/forgot-password");
      await anon.page.getByLabel(t("auth.email"), { exact: true }).fill(recruiterEmail);
      await anon.page.getByRole("button", { name: t("auth.forgotSubmit"), exact: true }).click();
      await expect(anon.page.getByRole("status")).toContainText(t("auth.forgotSent"));

      let resetUrl = "";
      await expect
        .poll(() => {
          if (!existsSync(outboxFile)) return "";
          const entries = JSON.parse(readFileSync(outboxFile, "utf-8")) as {
            to: string;
            body: string;
          }[];
          const match = [...entries].reverse().find((item) => item.to === recruiterEmail);
          const found = match?.body.match(
            /http:\/\/localhost:3000\/reset-password#token=[^\s"'<>]+/,
          );
          resetUrl = found?.[0] ?? "";
          return resetUrl;
        })
        .toContain("/reset-password#token=");

      const finalPassword = `final-synthetic-${suffix}`;
      await anon.page.goto(resetUrl);
      await expect(anon.page).toHaveURL("http://localhost:3000/reset-password");
      await anon.page.locator("#reset-password").fill(finalPassword);
      await anon.page.getByLabel(t("auth.confirmPassword"), { exact: true }).fill(finalPassword);
      await anon.page.getByRole("button", { name: t("auth.resetSubmit"), exact: true }).click();
      await expect(anon.page.getByRole("status")).toContainText(t("auth.resetSuccess"));
      await login(anon.page, recruiterEmail, finalPassword);
    }
  } finally {
    await anon.context.close();
  }

  expect(errors).toEqual([]);
});

test("T47, T48 & T49: operations tab RBAC, persistent scorecard, rejection reasons and inbound sources", async ({
  browser,
  page,
  context,
}) => {
  test.setTimeout(120000);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await allowOnlyLocal(context);

  const suffix = Date.now();
  await login(page, adminEmail);
  const headers = await csrfHeaders(context);
  const me = await (await context.request.get(`${apiBase}/auth/me`)).json();

  // T47: admin views Operations tab without internal technical jargon and switches window to 7 days.
  await page.goto("/settings");
  await page.getByRole("tab", { name: t("ops.title"), exact: true }).click();
  await expect(page.getByRole("heading", { name: t("ops.queuesTitle") })).toBeVisible();
  await expect(page.getByRole("heading", { name: t("ops.pipelinesTitle") })).toBeVisible();
  await expect(page.getByRole("heading", { name: t("ops.aiTitle") })).toBeVisible();
  const sevenDayResp = page.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === "/api/v1/settings/operations" &&
      new URL(response.url()).searchParams.get("days") === "7" &&
      response.status() === 200,
  );
  await page.getByRole("combobox", { name: t("ops.windowLabel") }).selectOption("7");
  await sevenDayResp;
  const opsBody = await page.locator("main").innerText();
  for (const jargon of ["LLM", "prompt", "JSON", "embedding", "Redis"]) {
    expect(opsBody).not.toContain(jargon);
  }
  await checkNoHorizontalOverflow(page);

  // Create lead and recruiter accounts for RBAC checks on /settings and /reports.
  const leadEmail = `e2e-t47-lead-${suffix}@example.invalid`;
  const recruiterEmail = `e2e-t49-rec-${suffix}@example.invalid`;
  for (const [email, role, name] of [
    [leadEmail, "lead", `Trưởng nhóm giả ${suffix}`],
    [recruiterEmail, "recruiter", `Recruiter giả ${suffix}`],
  ] as const) {
    const res = await context.request.post(`${apiBase}/users`, {
      headers,
      data: { email, full_name: name, password: defaultPassword, role },
    });
    expect(res.status()).toBe(201);
  }

  const leadCtx = await openFreshContext(browser);
  try {
    await login(leadCtx.page, leadEmail);
    await leadCtx.page.goto("/settings");
    await expect(leadCtx.page.getByRole("tab", { name: t("units.title") })).toBeVisible();
    await expect(leadCtx.page.getByRole("tab", { name: t("ops.title") })).toHaveCount(0);
  } finally {
    await leadCtx.context.close();
  }

  // Seed one Job with two synthetic CVs: one interviewed (scorecard), one rejected (reason code).
  const unitRes = await context.request.post(`${apiBase}/hiring-units`, {
    headers,
    data: { name: `Đơn vị giả T48 ${suffix}`, kind: "department" },
  });
  expect(unitRes.status()).toBe(201);
  const unit = await unitRes.json();
  const jobRes = await context.request.post(`${apiBase}/jobs`, {
    headers,
    data: {
      title: `Kỹ sư giả T48 ${suffix}`,
      hiring_unit_id: unit.id,
      owner_id: me.id,
      status: "open",
      must_have: ["Python"],
    },
  });
  expect(jobRes.status()).toBe(201);
  const job = await jobRes.json();

  for (const [idx, file] of ["cv_0045.docx", "cv_0046.docx"].entries()) {
    const up = await context.request.post(`${apiBase}/cv-files`, {
      headers,
      multipart: {
        job_id: job.id,
        files: {
          name: `t48-${idx}-${file}`,
          mimeType: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
          buffer: uniqueDocx(file, `t48-${suffix}-${idx}`),
        },
      },
    });
    expect(up.status()).toBe(200);
  }
  const ranking = await (
    await context.request.get(`${apiBase}/jobs/${job.id}/applications`)
  ).json();
  expect(ranking.items.length).toBeGreaterThanOrEqual(2);
  const [appInterview, appReject] = ranking.items;

  for (const to_stage of ["screening", "submitted"]) {
    const moveRes = await context.request.post(`${apiBase}/applications/${appInterview.id}/move`, {
      headers,
      data: { to_stage },
    });
    expect(moveRes.status()).toBe(200);
  }
  const interviewRes = await context.request.post(
    `${apiBase}/applications/${appInterview.id}/interviews`,
    {
      headers,
      data: {
        scheduled_at: "2026-12-12T09:00:00+07:00",
        duration_minutes: 60,
        location_or_link: "Phòng giả T48",
        interviewers: ["Người chấm giả"],
      },
    },
  );
  expect(interviewRes.status()).toBe(201);

  const rejectRes = await context.request.post(`${apiBase}/applications/${appReject.id}/move`, {
    headers,
    data: { to_stage: "rejected", rejected_reason: "thiếu kỹ năng" },
  });
  expect(rejectRes.status()).toBe(200);

  // T48: submit and verify persisted interview scorecard inside candidate drawer.
  await page.goto(`/jobs/${job.id}`);
  await page
    .getByRole("row")
    .filter({ hasText: t("stage.interview") })
    .getByRole("button")
    .first()
    .click();
  const drawer = page.getByRole("dialog");
  await drawer.getByRole("button", { name: t("scorecard.toggleOpen"), exact: true }).click();
  const form = drawer.getByRole("form", { name: `${t("scorecard.myTitle")} 1`, exact: true });
  await expect(form).toBeVisible();
  await form.getByLabel(t("scorecard.recommendation")).selectOption("yes");
  await form.getByLabel(t("scorecard.overall")).selectOption("4");
  const strengthNote = `Điểm mạnh mô phỏng T48 ${suffix}`;
  await form.getByLabel(t("scorecard.strengths")).fill(strengthNote);
  const savedCard = page.waitForResponse(
    (response) =>
      response.url().endsWith("/scorecards/me") &&
      response.request().method() === "PUT" &&
      response.status() === 200,
  );
  await form.getByRole("button", { name: t("scorecard.save"), exact: true }).click();
  await savedCard;

  await page.reload();
  await page
    .getByRole("row")
    .filter({ hasText: t("stage.interview") })
    .getByRole("button")
    .first()
    .click();
  const reloadedDrawer = page.getByRole("dialog");
  await reloadedDrawer
    .getByRole("button", { name: t("scorecard.toggleOpen"), exact: true })
    .click();
  await expect(reloadedDrawer.getByText(`${t("scorecard.average")}: 4/5`)).toBeVisible();
  await expect(
    reloadedDrawer.locator("li").filter({ hasText: strengthNote }).first(),
  ).toBeVisible();
  await expect(reloadedDrawer.getByLabel(t("scorecard.strengths"))).toHaveValue(strengthNote);

  // T48 & T49: lazy rejection-reasons and mailbox-wide inbound-sources cards on /reports.
  await page.goto("/reports");
  const rejResp = page.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === "/api/v1/reports/rejections" &&
      response.status() === 200,
  );
  await page.getByRole("button", { name: t("reports.rejectionsOpen"), exact: true }).click();
  await rejResp;
  await expect(
    page.getByRole("cell", { name: t("reports.rejection.missing_skills") }),
  ).toBeVisible();

  const srcRespPromise = page.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === "/api/v1/reports/sources" && response.status() === 200,
  );
  await page.getByRole("button", { name: t("reports.sourcesOpen"), exact: true }).click();
  const srcResp = await srcRespPromise;
  const srcParams = new URL(srcResp.url()).searchParams;
  expect(srcParams.has("recruiter_id")).toBe(false);
  expect(srcParams.has("job_id")).toBe(false);
  expect(srcParams.has("hiring_unit_id")).toBe(false);
  await expect(page.getByRole("cell", { name: t("reports.source.topcv") })).toBeVisible();
  await expect(page.getByRole("cell", { name: t("reports.source.linkedin") })).toBeVisible();
  await checkNoHorizontalOverflow(page);

  // Recruiter sees rejection card toggle but never sees mailbox-wide inbound sources toggle.
  const recCtx = await openFreshContext(browser);
  try {
    await login(recCtx.page, recruiterEmail);
    await recCtx.page.goto("/reports");
    await expect(
      recCtx.page.getByRole("button", { name: t("reports.rejectionsOpen"), exact: true }),
    ).toBeVisible();
    await expect(
      recCtx.page.getByRole("button", { name: t("reports.sourcesOpen"), exact: true }),
    ).toHaveCount(0);
  } finally {
    await recCtx.context.close();
  }

  expect(errors).toEqual([]);
});
