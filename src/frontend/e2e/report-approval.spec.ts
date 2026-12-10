import { expect, test, type BrowserContext, type Page } from "@playwright/test";
import { t } from "../src/i18n/vi";
import { reportDraftPeriod } from "../src/lib/report-draft-types";

const apiBase = "http://localhost:8000";
const email = "browser-report-approval@example.invalid";
const reviewedText = "Dữ liệu tổng hợp đã được trưởng nhóm kiểm tra.";

type CreatedReport = { id: string; from_date: string; to_date: string };
type DeliveryEvidence = { sent_count: number; last_text: string | null; failed_count: number };

async function deliveryEvidence(context: BrowserContext): Promise<DeliveryEvidence> {
  const response = await context.request.get(`${apiBase}/__e2e__/report-deliveries`);
  expect(response.status()).toBe(200);
  return response.json();
}

async function createReport(page: Page, date: string): Promise<CreatedReport> {
  await page.getByLabel(t("reportDrafts.date"), { exact: true }).fill(date);
  const responsePromise = page.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === "/api/v1/report-drafts" &&
      response.request().method() === "POST",
  );
  await page.getByRole("button", { name: t("reportDrafts.create"), exact: true }).click();
  const response = await responsePromise;
  expect(response.status()).toBe(202);
  const report: CreatedReport = await response.json();
  const detail = page.getByRole("region", { name: t("reportDrafts.detail"), exact: true });
  await expect(detail.getByText(t("reportDrafts.status.ready"), { exact: true })).toBeVisible();
  await expect(
    detail.getByRole("textbox", { name: t("reportDrafts.reviewText"), exact: true }),
  ).not.toHaveAttribute("readonly");
  return report;
}

async function checkSnapshot(page: Page) {
  const snapshot = page.getByRole("region", { name: t("reportDrafts.snapshot"), exact: true });
  await expect(snapshot.locator("dd")).toHaveCount(7);
  for (const value of await snapshot.locator("dd").allTextContents()) {
    expect(value).toMatch(/^\d[\d.]*$/);
  }
  await expect(snapshot.getByText(t("reports.draft"), { exact: true })).toBeVisible();
  await expect(snapshot.locator("input, textarea")).toHaveCount(0);
  await expect(snapshot).not.toContainText("@");
  await expect(snapshot).not.toContainText("Tài khoản giả");
}

async function approve(page: Page, id: string) {
  await page.getByRole("button", { name: t("reportDrafts.preview"), exact: true }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("region", { name: t("reportDrafts.snapshot") })).toBeVisible();
  await expect(dialog.getByText(t("reports.draft"), { exact: true })).toBeVisible();
  const responsePromise = page.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === `/api/v1/report-drafts/${id}/approve` &&
      response.request().method() === "POST",
  );
  await dialog.getByRole("button", { name: t("reportDrafts.approve"), exact: true }).click();
  expect((await responsePromise).status()).toBe(200);
  const approved = page.getByRole("textbox", { name: t("reportDrafts.approvedText"), exact: true });
  await expect(approved).toHaveAttribute("readonly");
  await expect(page.getByRole("button", { name: t("reportDrafts.save"), exact: true })).toHaveCount(
    0,
  );
  await expect(
    page.getByRole("button", { name: t("reportDrafts.regenerate"), exact: true }),
  ).toHaveCount(0);
}

async function checkWidth(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  );
}

test("a manager reviews, explicitly approves and sends the frozen report, then retries only a known Telegram failure", async ({
  page,
  context,
}) => {
  test.setTimeout(120000);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await context.route("**/*", (route) =>
    ["localhost", "127.0.0.1"].includes(new URL(route.request().url()).hostname)
      ? route.continue()
      : route.abort(),
  );
  await page.goto("/login");
  await page.getByLabel(t("auth.email"), { exact: true }).fill(email);
  await page.getByLabel(t("auth.password"), { exact: true }).fill("synthetic-browser-password");
  await page.getByRole("button", { name: t("auth.login"), exact: true }).click();
  await expect(page).toHaveURL("/");
  await page.goto("/reports");
  await page.getByRole("link", { name: t("reportDrafts.title"), exact: true }).click();
  await expect(page).toHaveURL("/reports/drafts");
  await expect(
    page.getByRole("heading", { name: t("reportDrafts.title"), exact: true }),
  ).toBeVisible();

  const first = await createReport(page, "2026-12-05");
  await checkSnapshot(page);
  expect(await deliveryEvidence(context)).toMatchObject({ sent_count: 0, failed_count: 0 });
  await expect(page.getByRole("region", { name: t("reportDrafts.deliveries") })).toHaveCount(0);
  const review = page.getByRole("textbox", { name: t("reportDrafts.reviewText"), exact: true });
  await review.fill(reviewedText);
  await expect(page.getByRole("button", { name: t("reportDrafts.preview") })).toBeDisabled();
  const savedResponse = page.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === `/api/v1/report-drafts/${first.id}` &&
      response.request().method() === "PATCH",
  );
  await page.getByRole("button", { name: t("reportDrafts.save"), exact: true }).click();
  expect((await savedResponse).status()).toBe(200);
  await expect(page.getByRole("button", { name: t("reportDrafts.preview") })).toBeEnabled();
  const selfEmail = page.getByRole("checkbox", {
    name: /browser-report-approval@example\.invalid/,
  });
  await expect(selfEmail).toBeChecked();
  const telegram = page.getByRole("checkbox", { name: t("reportDrafts.telegram"), exact: true });
  await expect(telegram).not.toBeChecked();
  await telegram.check();
  await page.getByRole("button", { name: t("reportDrafts.preview"), exact: true }).click();
  const preview = page.getByRole("dialog");
  await expect(preview.getByRole("region", { name: t("reportDrafts.sendText") })).toContainText(
    reviewedText,
  );
  await expect(preview.getByRole("region", { name: t("reportDrafts.targets") })).toContainText(
    email,
  );
  await expect(
    preview.getByText(
      `${t("reportDrafts.telegram")}${t("common.separator")}${t("reportDrafts.selected")}`,
      { exact: true },
    ),
  ).toBeVisible();
  await expect(
    preview.getByRole("region", { name: t("reportDrafts.snapshot") }).locator("dd"),
  ).toHaveCount(7);
  expect((await deliveryEvidence(context)).sent_count).toBe(0);
  // Cancelling the preview cannot trigger a delivery. The helper opens the final confirmation again.
  await preview.getByRole("button", { name: t("common.cancel"), exact: true }).click();
  await approve(page, first.id);
  const history = page.getByRole("region", { name: t("reportDrafts.deliveries"), exact: true });
  await expect(history.getByText(t("reportDrafts.delivery.sent"), { exact: true })).toHaveCount(2);
  await expect.poll(async () => (await deliveryEvidence(context)).sent_count).toBe(1);
  const sent = await deliveryEvidence(context);
  expect(sent.last_text).toContain(reviewedText);
  expect(sent.last_text).not.toContain(email);
  await expect(page.getByRole("textbox", { name: t("reportDrafts.approvedText") })).toHaveValue(
    reviewedText,
  );
  await checkWidth(page);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: test.info().outputPath("t45-report-approved-desktop.png"),
    fullPage: true,
  });
  await page.setViewportSize({ width: 768, height: 1024 });
  await checkWidth(page);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: test.info().outputPath("t45-report-approved-tablet.png"),
    fullPage: true,
  });

  await page.reload();
  const firstPeriod = reportDraftPeriod(first);
  await page
    .getByRole("table", { name: t("reportDrafts.title"), exact: true })
    .getByRole("row")
    .filter({ hasText: firstPeriod })
    .getByRole("button", { name: t("reportDrafts.open"), exact: true })
    .click();
  await expect(page.getByRole("textbox", { name: t("reportDrafts.approvedText") })).toHaveAttribute(
    "readonly",
  );
  await expect(history.getByText(t("reportDrafts.delivery.sent"), { exact: true })).toHaveCount(2);
  expect((await deliveryEvidence(context)).sent_count).toBe(1);

  const csrf = (await context.cookies()).find((cookie) => cookie.name === "csrf_token")!.value;
  const failure = await context.request.post(`${apiBase}/__e2e__/report-failure`, {
    headers: { "X-CSRF-Token": csrf, Origin: "http://localhost:3000" },
    data: { fail: true },
  });
  expect(failure.ok()).toBe(true);
  const second = await createReport(page, "2026-12-04");
  await selfEmail.uncheck();
  await telegram.check();
  await approve(page, second.id);
  await expect(history.getByText(t("reportDrafts.delivery.failed"), { exact: true })).toBeVisible();
  await expect(history.getByRole("listitem")).toHaveCount(1);
  await expect(
    history.getByRole("button", { name: t("reportDrafts.retryDelivery"), exact: true }),
  ).toHaveCount(1);
  expect(await deliveryEvidence(context)).toMatchObject({ sent_count: 1, failed_count: 1 });
  await page.setViewportSize({ width: 1280, height: 800 });
  await checkWidth(page);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({ path: test.info().outputPath("t45-report-failed.png"), fullPage: true });
  await history.getByRole("button", { name: t("reportDrafts.retryDelivery"), exact: true }).click();
  await expect(history.getByText(t("reportDrafts.delivery.sent"), { exact: true })).toBeVisible();
  await expect(
    history.getByRole("button", { name: t("reportDrafts.retryDelivery"), exact: true }),
  ).toHaveCount(0);
  await expect.poll(async () => (await deliveryEvidence(context)).sent_count).toBe(2);
  expect((await deliveryEvidence(context)).failed_count).toBe(1);
  await expect(page.getByRole("textbox", { name: t("reportDrafts.approvedText") })).toHaveAttribute(
    "readonly",
  );
  expect(errors).toEqual([]);
});
