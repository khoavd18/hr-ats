import { expect, test, type BrowserContext, type Page } from "@playwright/test";
import { t } from "../src/i18n/vi";

const apiBase = "http://localhost:8000/api/v1";
const adminEmail = "browser-t61-admin@example.invalid";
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
  await expect(page).toHaveURL("/", { timeout: 15000 });
}

async function checkNoHorizontalOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  );
}

test("T54–T60: diagnostics, interviews hub, bulk email, hiring unit report, audit log, placements & activities", async ({
  page,
  context,
}) => {
  test.setTimeout(180000);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await allowOnlyLocal(context);

  await login(page, adminEmail);

  const jobsRes = await context.request.get(`${apiBase}/jobs?page_size=100`);
  expect(jobsRes.status()).toBe(200);
  const jobsBody = (await jobsRes.json()) as { items: { id: string; title: string }[] };
  const seededJob = jobsBody.items.find((item) => item.title.includes("T61 E2E"));
  expect(seededJob).toBeTruthy();
  const jobId = seededJob!.id;

  // 1) T54: Connection diagnostics in /settings -> Giám sát hệ thống.
  await page.goto("/settings");
  await page.getByRole("tab", { name: t("ops.title"), exact: true }).click();
  await expect(page.getByRole("heading", { name: t("ops.connectionsTitle") })).toBeVisible();
  const zaloCard = page
    .locator("div.rounded-md.border")
    .filter({ has: page.getByRole("heading", { name: t("ops.conn.zalo") }) });
  const diagResp = page.waitForResponse(
    (resp) =>
      resp.url().endsWith("/settings/operations/connections/zalo/test") &&
      resp.request().method() === "POST" &&
      resp.status() === 200,
  );
  await zaloCard.getByRole("button", { name: t("ops.connTest"), exact: true }).click();
  await diagResp;
  await expect(zaloCard.getByRole("status")).toBeVisible();
  await checkNoHorizontalOverflow(page);

  // 2) T56: /interviews hub with conflict alert, .ics download & inline Scorecard save.
  await page.goto("/interviews");
  await expect(page.getByRole("heading", { name: t("interviews.title") })).toBeVisible();
  await expect(page.getByText(t("interviews.conflictBadge")).first()).toBeVisible();
  const icsDownloadPromise = page.waitForEvent("download");
  await page
    .getByRole("button", { name: t("recruitment.downloadIcs") })
    .first()
    .click();
  const icsDownload = await icsDownloadPromise;
  expect(icsDownload.suggestedFilename()).toMatch(/^interview-.*\.ics$/);

  await page
    .getByRole("button", { name: t("scorecard.toggleOpen") })
    .first()
    .click();
  const saveCardResp = page.waitForResponse(
    (resp) =>
      resp.url().includes("/scorecards/me") &&
      resp.request().method() === "PUT" &&
      resp.status() === 200,
  );
  await page.getByLabel(t("scorecard.recommendation")).first().selectOption("yes");
  await page.getByLabel(t("scorecard.overall")).first().selectOption("4");
  await page
    .getByRole("button", { name: t("scorecard.save"), exact: true })
    .first()
    .click();
  await saveCardResp;
  await expect(page.getByText(t("scorecard.mineBadge")).first()).toBeVisible();
  await checkNoHorizontalOverflow(page);

  // 3) T57: Bulk email preview + mandatory ConfirmDialog send on /jobs/{id}.
  await page.goto(`/jobs/${jobId}`);
  await expect(page.getByRole("button", { name: "Ứng viên T61 Một" })).toBeVisible();
  await page.getByLabel(t("bulk.selectAll"), { exact: true }).check();
  await page.getByRole("button", { name: t("bulkEmail.open"), exact: true }).click();

  const bulkDialog = page.getByRole("dialog", { name: t("bulkEmail.title") });
  await expect(bulkDialog).toBeVisible();
  const templateSelect = bulkDialog.getByLabel(t("bulkEmail.templateLabel"), { exact: true });
  await expect(templateSelect.locator("option")).not.toHaveCount(1);
  // Select the "reject" or "cv_received" starter template (does not require interview time).
  const firstTemplateValue = await templateSelect.evaluate((el: HTMLSelectElement) => {
    const opts = Array.from(el.options).filter((o) => o.value !== "");
    const preferred = opts.find((o) => o.text.includes("Từ chối") || o.text.includes("nhận CV"));
    return (preferred ?? opts[0])?.value ?? "";
  });
  expect(firstTemplateValue).not.toBe("");
  await templateSelect.selectOption(firstTemplateValue);

  const previewResp = page.waitForResponse(
    (resp) =>
      resp.url().endsWith(`/jobs/${jobId}/emails/bulk-preview`) &&
      resp.request().method() === "POST" &&
      resp.status() === 200,
  );
  await bulkDialog.getByRole("button", { name: t("bulkEmail.previewButton"), exact: true }).click();
  await previewResp;
  await expect(bulkDialog.getByText("cand-t61-1@example.invalid")).toBeVisible();

  await bulkDialog.getByRole("button", { name: /Gửi \d+ email/ }).click();
  const confirmSendDialog = page.getByRole("dialog", { name: t("bulkEmail.confirmTitle") });
  await expect(confirmSendDialog).toBeVisible();
  const sendResp = page.waitForResponse(
    (resp) =>
      resp.url().endsWith(`/jobs/${jobId}/emails/bulk-send`) &&
      resp.request().method() === "POST" &&
      resp.status() === 202,
  );
  await confirmSendDialog
    .getByRole("button", { name: t("bulkEmail.confirmAction"), exact: true })
    .click();
  await sendResp;
  await expect(bulkDialog).toHaveCount(0);
  await checkNoHorizontalOverflow(page);

  // 4) T58: HiringUnit performance card + Excel export on /reports, and Vietnamese Audit Log labels.
  await page.goto("/reports");
  await page.getByRole("button", { name: t("reports.hiringUnitsOpen"), exact: true }).click();
  const unitsSection = page.locator("section", {
    has: page.getByRole("heading", { name: t("reports.hiringUnitsTitle") }),
  });
  await expect(unitsSection.getByText("Khách hàng T61 E2E")).toBeVisible();
  const unitDownloadPromise = page.waitForEvent("download");
  await unitsSection.getByRole("button", { name: t("ranking.export"), exact: true }).click();
  const unitDownload = await unitDownloadPromise;
  expect(unitDownload.suggestedFilename()).toMatch(/^don-vi-tuyen-.*\.xlsx$/);
  await checkNoHorizontalOverflow(page);

  await page.goto("/settings");
  await page.getByRole("tab", { name: t("privacy.title"), exact: true }).click();
  await page.getByRole("tab", { name: t("privacy.audit"), exact: true }).click();
  await expect(
    page.getByRole("cell", { name: t("privacy.action.emailBulkConfirmed") }).first(),
  ).toBeVisible();
  await expect(
    page.getByRole("cell", { name: t("privacy.action.operationsConnectionTest") }).first(),
  ).toBeVisible();
  await checkNoHorizontalOverflow(page);

  // 5) T59: /placements hub, expiring guarantee alert, Excel export & ConfirmDialog complete.
  await page.goto("/placements");
  await expect(page.getByRole("heading", { name: t("placements.title") })).toBeVisible();
  await expect(page.getByText("Ứng viên T61 Một")).toBeVisible();
  await expect(page.getByRole("button", { name: t("placements.expiringAction") })).toBeVisible();

  const plDownloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: t("ranking.export"), exact: true }).click();
  const plDownload = await plDownloadPromise;
  expect(plDownload.suggestedFilename()).toMatch(/^nhan-viec-bao-hanh-.*\.xlsx$/);

  const placementRow = page.locator("tr", { hasText: "Ứng viên T61 Một" }).first();
  await placementRow.getByRole("button", { name: t("placements.markCompleted") }).click();
  const completeDialog = page.getByRole("dialog", { name: t("placements.completeTitle") });
  await expect(completeDialog).toBeVisible();
  const patchPlResp = page.waitForResponse(
    (resp) =>
      resp.url().includes("/placements/") &&
      resp.request().method() === "PATCH" &&
      resp.status() === 200,
  );
  await completeDialog
    .getByRole("button", { name: t("placements.markCompleted"), exact: true })
    .click();
  await patchPlResp;
  await expect(placementRow.getByText(t("recruitment.placement.completed"))).toBeVisible();
  await checkNoHorizontalOverflow(page);

  // 6) T60: /activities timeline, type filter chip, zero private note/PII leak & profile drawer.
  await page.goto("/activities");
  await expect(page.getByRole("heading", { name: t("activities.title") })).toBeVisible();
  await expect(
    page.locator("article").getByText(t("profile.activity.stage_changed")).first(),
  ).toBeVisible();
  const bodyText = await page.locator("main").innerText();
  expect(bodyText).not.toContain("Bí mật ghi chú T61 không được lộ");
  expect(bodyText).not.toContain("cand-t61-1@example.invalid");
  expect(bodyText).not.toContain("0900777888");

  await page
    .getByRole("button", { name: t("interviews.viewProfile") })
    .first()
    .click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await checkNoHorizontalOverflow(page);

  expect(errors).toEqual([]);
});
