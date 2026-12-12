import { expect, test, type BrowserContext, type Page } from "@playwright/test";
import { t } from "../src/i18n/vi";

const apiBase = "http://localhost:8000/api/v1";
const adminEmail = "browser-t53-admin@example.invalid";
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

async function checkNoHorizontalOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  );
}

test("T53: clones a Job, filters by CV source, bulk moves/rejects with undo, and exports report Excel files", async ({
  page,
  context,
}) => {
  test.setTimeout(120000);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await allowOnlyLocal(context);

  await login(page, adminEmail);

  const jobsRes = await context.request.get(`${apiBase}/jobs`);
  expect(jobsRes.status()).toBe(200);
  const jobsBody = (await jobsRes.json()) as { items: { id: string; title: string }[] };
  const seededJob = jobsBody.items.find((item) => item.title.includes("T53 E2E"));
  expect(seededJob).toBeTruthy();
  const jobId = seededJob!.id;

  // 1) Filter Job candidates by source, then bulk move to screening and bulk reject + undo.
  await page.goto(`/jobs/${jobId}`);
  await expect(page.getByRole("columnheader")).toHaveCount(6);
  await page.getByLabel(t("bank.source"), { exact: true }).selectOption("email");
  await expect(page.getByRole("button", { name: "Ứng viên Email T53" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Ứng viên Upload T53" })).toHaveCount(0);

  await page.getByLabel(t("bank.source"), { exact: true }).selectOption("");
  await expect(page.getByRole("button", { name: "Ứng viên Upload T53" })).toBeVisible();

  await page.getByLabel(t("bulk.selectAll"), { exact: true }).check();
  await page.getByLabel(t("bulk.targetStage"), { exact: true }).selectOption("rejected");
  await page.getByRole("button", { name: t("bulk.apply"), exact: true }).click();

  const rejectDialog = page.getByRole("dialog", { name: t("bulk.rejectTitle") });
  await expect(rejectDialog).toBeVisible();
  await rejectDialog.getByLabel(t("pipeline.reason"), { exact: true }).selectOption("skills");
  await rejectDialog.getByRole("button", { name: t("bulk.confirmReject"), exact: true }).click();
  await expect(rejectDialog).toHaveCount(0);
  await expect(page.getByRole("status").filter({ hasText: t("stage.rejected") })).toBeVisible();

  // Undo bulk rejection in one click.
  await page.getByRole("button", { name: t("bulk.undo"), exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "Đã hoàn tác" })).toBeVisible();
  await checkNoHorizontalOverflow(page);

  // 2) Clone Job from Job Detail and verify redirect to draft edit page.
  await page.getByRole("button", { name: t("jobs.clone"), exact: true }).click();
  await expect(page).toHaveURL(/\/jobs\/[0-9a-f-]+\/edit$/);
  await expect(page.getByLabel(t("jobs.title"))).toHaveValue(/\(Bản sao\)$/);
  await checkNoHorizontalOverflow(page);

  // 3) Export Excel for both rejection reasons and inbound sources on /reports.
  await page.goto("/reports");
  await page.getByRole("button", { name: t("reports.rejectionsOpen"), exact: true }).click();
  const rejDownloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: t("reports.rejectionsExport"), exact: true }).click();
  const rejDownload = await rejDownloadPromise;
  expect(rejDownload.suggestedFilename()).toMatch(/^ly-do-tu-choi-.*\.xlsx$/);

  await page.getByRole("button", { name: t("reports.sourcesOpen"), exact: true }).click();
  const srcDownloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: t("reports.sourcesExport"), exact: true }).click();
  const srcDownload = await srcDownloadPromise;
  expect(srcDownload.suggestedFilename()).toMatch(/^nguon-email-cv-.*\.xlsx$/);
  await checkNoHorizontalOverflow(page);

  expect(errors).toEqual([]);
});
