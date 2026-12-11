import { expect, test } from "@playwright/test";
import { t } from "../src/i18n/vi";

test.beforeEach(async ({ page, context }) => {
  await context.route("**/*", (route) => {
    const host = new URL(route.request().url()).hostname;
    return ["localhost", "127.0.0.1"].includes(host) ? route.continue() : route.abort();
  });
  await page.goto("/login");
  await page.getByLabel(t("auth.email"), { exact: true }).fill("browser-upgrade@example.invalid");
  await page.getByLabel(t("auth.password"), { exact: true }).fill("synthetic-browser-password");
  await page.getByRole("button", { name: t("auth.login"), exact: true }).click();
  await expect(page).toHaveURL("/");
});

test("HR reviews an email identity claim and corrects sensitive synthetic CV text", async ({
  page,
}, info) => {
  await page.getByRole("link", { name: t("nav.cvReview"), exact: true }).click();
  const identity = page.getByRole("row").filter({ hasText: "upgrade-identity.docx" });
  await identity.getByRole("button", { name: t("review.open") }).click();
  const dialog = page.getByRole("dialog");
  const submit = dialog.getByRole("button", { name: t("review.submit") });
  await expect(submit).toBeDisabled();
  await dialog.getByRole("checkbox", { name: t("review.confirmIdentity") }).check();
  await expect(submit).toBeEnabled();
  await page.screenshot({ path: info.outputPath("cv-review-desktop.png"), fullPage: true });
  await submit.click();
  await expect(dialog).not.toBeVisible();
  await expect(identity).not.toBeVisible();

  const privacy = page.getByRole("row").filter({ hasText: "upgrade-privacy.docx" });
  await privacy.getByRole("button", { name: t("review.open") }).click();
  const text = dialog.getByLabel(t("review.text"));
  const corrected = (await text.inputValue()).replace(/^Passport:.*(?:\r?\n)?/m, "");
  await text.fill(corrected);
  await expect(submit).toBeDisabled();
  await dialog.getByRole("button", { name: t("review.check") }).click();
  await expect(submit).toBeEnabled();
  await page.setViewportSize({ width: 768, height: 900 });
  await page.screenshot({ path: info.outputPath("cv-review-tablet.png"), fullPage: true });
  await submit.click();
  await expect(dialog).not.toBeVisible();
  await expect(privacy).not.toBeVisible();
});

test("Google Calendar workflow creates once, updates, retries and cancels through authenticated APIs", async ({
  page,
}, info) => {
  // Give the journey room for its existing independent 25-second delivery checks.
  test.setTimeout(120000);
  const fixtures = await (
    await page.request.get("http://localhost:8000/__e2e__/upgrade-info")
  ).json();
  await page.goto(`/applications/${fixtures.application_id}`);
  const form = page.getByRole("form", { name: t("recruitment.schedule"), exact: true });
  await form.getByLabel(t("recruitment.scheduledAt")).fill("2026-12-11T09:00");
  const created = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" &&
      response.url().endsWith(`/applications/${fixtures.application_id}/interviews`),
  );
  await form.getByRole("button", { name: t("recruitment.schedule"), exact: true }).click();
  const interview = await (await created).json();
  const state = async () =>
    (await page.request.get(`http://localhost:8000/__e2e__/calendar-state/${interview.id}`)).json();
  const calendar = page.getByRole("region", { name: t("calendar.title"), exact: true });
  await expect(calendar).toContainText(t("calendar.status.synced"), { timeout: 25000 });
  await expect(calendar.getByRole("link", { name: t("calendar.openMeet") })).toHaveAttribute(
    "href",
    "https://meet.google.com/aaa-bbbb-ccc",
  );
  expect(await state()).toMatchObject({ active: true, created: 1 });
  await page.getByRole("button", { name: t("calendar.reschedule"), exact: true }).click();
  const change = page.getByRole("form", { name: `${t("calendar.reschedule")} 1`, exact: true });
  await change.getByLabel(t("recruitment.scheduledAt")).fill("2026-12-12T14:45");
  await change.getByRole("button", { name: t("calendar.reschedule"), exact: true }).click();
  await expect
    .poll(async () => (await state()).event?.extendedProperties?.private?.hrAtsRevision, {
      timeout: 25000,
    })
    .toBe("2");
  await expect(calendar).toContainText(t("calendar.status.synced"));
  await calendar.getByRole("button", { name: t("calendar.retry") }).click();
  await expect
    .poll(async () => (await state()).event?.extendedProperties?.private?.hrAtsRevision, {
      timeout: 25000,
    })
    .toBe("3");
  expect((await state()).created).toBe(1);
  await expect(calendar).toContainText(t("calendar.status.synced"));
  await page.screenshot({ path: info.outputPath("google-calendar-synced.png"), fullPage: true });
  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: t("recruitment.cancelInterview"), exact: true }).click();
  await expect.poll(async () => (await state()).deleted, { timeout: 25000 }).toBe(1);
  expect((await state()).active).toBe(false);
});
