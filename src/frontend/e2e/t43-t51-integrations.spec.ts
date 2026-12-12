import { existsSync, readFileSync } from "node:fs";
import { expect, test, type Browser, type BrowserContext, type Page } from "@playwright/test";
import { t } from "../src/i18n/vi";

const apiBase = "http://localhost:8000/api/v1";
const adminEmail = "browser-t52-admin@example.invalid";
const recruiterEmail = "browser-t52-recruiter@example.invalid";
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

async function openFreshContext(browser: Browser) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await allowOnlyLocal(context);
  const page = await context.newPage();
  return { context, page };
}

async function findSeededJobId(context: BrowserContext): Promise<string> {
  const res = await context.request.get(`${apiBase}/jobs`);
  expect(res.status()).toBe(200);
  const body = (await res.json()) as { items: { id: string; title: string }[] };
  const match = body.items.find((item) => item.title.includes("T52 E2E"));
  expect(match).toBeTruthy();
  return match!.id;
}

test("T43: enables job publishing, confirms publish/unpublish, verifies snapshot & receipt and RBAC", async ({
  browser,
  page,
  context,
}) => {
  test.setTimeout(120000);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await allowOnlyLocal(context);

  await login(page, adminEmail);
  const jobId = await findSeededJobId(context);

  // Enable job-publishing integration in /settings -> Tích hợp.
  await page.goto("/settings");
  await page.getByRole("tab", { name: t("integrations.title"), exact: true }).click();
  const pubSection = page.locator("section", {
    has: page.getByRole("heading", { name: t("integrations.kind.job-publishing"), exact: true }),
  });
  await expect(pubSection).toBeVisible();
  const enableBtn = pubSection.getByRole("button", { name: t("integrations.enable"), exact: true });
  if (await enableBtn.isVisible()) {
    await enableBtn.click();
  }
  await expect(pubSection.getByText(t("integrations.enabled"), { exact: true })).toBeVisible();
  await checkNoHorizontalOverflow(page);

  // Open Job Detail -> Info tab -> lazy JobPublicationsCard.
  await page.goto(`/jobs/${jobId}`);
  await page.getByRole("tab", { name: t("ranking.info"), exact: true }).click();
  await page.getByRole("button", { name: t("publications.open"), exact: true }).click();

  const webhookCard = page
    .locator("div.rounded-md.border")
    .filter({ hasText: t("publications.channel.webhook") })
    .first();
  await expect(webhookCard).toBeVisible();
  await expect(
    webhookCard.getByText(t("publications.status.not_published"), { exact: true }),
  ).toBeVisible();

  // Publish requires explicit ConfirmDialog approval.
  await webhookCard.getByRole("button", { name: t("publications.publish"), exact: true }).click();
  const publishDialog = page.getByRole("dialog", { name: t("publications.confirmPublishTitle") });
  await expect(publishDialog).toBeVisible();
  const publishResp = page.waitForResponse(
    (resp) =>
      resp.url().endsWith(`/jobs/${jobId}/publications/webhook/publish`) &&
      resp.request().method() === "POST" &&
      resp.status() === 200,
  );
  await publishDialog.getByRole("button", { name: t("publications.publish"), exact: true }).click();
  await publishResp;
  await expect(publishDialog).toHaveCount(0);
  await expect(
    webhookCard.getByText(t("publications.status.pending"), { exact: true }),
  ).toBeVisible();

  // Verify snapshot excludes internal salary/owner PII and post receipt when launcher exposes token.
  const pubOutboxFile = process.env.E2E_PUB_OUTBOX_FILE;
  const publishToken = process.env.E2E_PUBLISH_SERVICE_TOKEN;
  if (pubOutboxFile && publishToken) {
    let deliveryId = "";
    await expect
      .poll(() => {
        if (!existsSync(pubOutboxFile)) return "";
        const events = JSON.parse(readFileSync(pubOutboxFile, "utf-8")) as {
          event_id: string;
          job_id: string;
          channel: string;
          revision: number;
        }[];
        const found = [...events]
          .reverse()
          .find((ev) => ev.job_id === jobId && ev.channel === "webhook" && ev.revision === 1);
        deliveryId = found?.event_id ?? "";
        return deliveryId;
      })
      .not.toBe("");

    const snapRes = await context.request.get(
      `${apiBase}/integrations/publications/${jobId}/webhook`,
      { headers: { Authorization: `Bearer ${publishToken}` } },
    );
    expect(snapRes.status()).toBe(200);
    const snap = (await snapRes.json()) as Record<string, unknown>;
    expect(snap.action).toBe("publish");
    expect(snap.revision).toBe(1);
    expect("salary_min" in snap).toBe(false);
    expect("salary_max" in snap).toBe(false);
    expect("owner_email" in snap).toBe(false);
    expect("hiring_unit" in snap).toBe(false);

    const receiptRes = await context.request.post(
      `${apiBase}/integrations/publications/${jobId}/webhook/receipt`,
      {
        headers: { Authorization: `Bearer ${publishToken}` },
        data: {
          delivery_id: deliveryId,
          revision: 1,
          status: "published",
          external_id: "ext-e2e-52",
          external_url: "https://careers.example.com/jobs/e2e-52",
        },
      },
    );
    expect(receiptRes.status()).toBe(200);
    expect((await receiptRes.json()).applied).toBe(true);

    await page.reload();
    await page.getByRole("tab", { name: t("ranking.info"), exact: true }).click();
    await page.getByRole("button", { name: t("publications.open"), exact: true }).click();
    const publishedCard = page
      .locator("div.rounded-md.border")
      .filter({ hasText: t("publications.channel.webhook") })
      .first();
    await expect(
      publishedCard.getByText(t("publications.status.published"), { exact: true }),
    ).toBeVisible();
    const viewLink = publishedCard.getByRole("link", { name: t("publications.viewPost") });
    await expect(viewLink).toHaveAttribute("href", "https://careers.example.com/jobs/e2e-52");

    // Unpublish also requires ConfirmDialog confirmation.
    await publishedCard
      .getByRole("button", { name: t("publications.unpublish"), exact: true })
      .click();
    const unpublishDialog = page.getByRole("dialog", {
      name: t("publications.confirmUnpublishTitle"),
    });
    await expect(unpublishDialog).toBeVisible();
    const unpublishResp = page.waitForResponse(
      (resp) =>
        resp.url().endsWith(`/jobs/${jobId}/publications/webhook/unpublish`) &&
        resp.request().method() === "POST" &&
        resp.status() === 200,
    );
    await unpublishDialog
      .getByRole("button", { name: t("publications.unpublish"), exact: true })
      .click();
    await unpublishResp;
    await expect(
      publishedCard.getByText(t("publications.status.pending"), { exact: true }),
    ).toBeVisible();
  }
  await checkNoHorizontalOverflow(page);

  // Recruiter must not see JobPublicationsCard on Job Info tab.
  const recCtx = await openFreshContext(browser);
  try {
    await login(recCtx.page, recruiterEmail);
    await recCtx.page.goto(`/jobs/${jobId}`);
    await recCtx.page.getByRole("tab", { name: t("ranking.info"), exact: true }).click();
    await expect(
      recCtx.page.getByRole("button", { name: t("publications.open"), exact: true }),
    ).toHaveCount(0);
  } finally {
    await recCtx.context.close();
  }

  expect(errors).toEqual([]);
});

test("T51: manages Zalo templates, enforces consent, previews & confirms ZNS send and cancels draft", async ({
  page,
  context,
}) => {
  test.setTimeout(120000);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await allowOnlyLocal(context);

  await login(page, adminEmail);
  const jobId = await findSeededJobId(context);

  // Manage Zalo templates in /settings -> Mẫu Zalo.
  await page.goto("/settings");
  await page.getByRole("tab", { name: t("zaloTemplates.title"), exact: true }).click();
  await page.getByLabel(t("zaloTemplates.code"), { exact: true }).fill("ZNS_E2E_52");
  await page.getByLabel(t("zaloTemplates.name"), { exact: true }).fill("Mời phỏng vấn E2E");
  await page
    .getByRole("combobox", { name: t("zaloTemplates.purpose") })
    .selectOption("interview_invite");
  await page
    .getByLabel(t("zaloTemplates.paramKeys"), { exact: true })
    .fill("candidate_name, time_slot");
  await page.getByRole("button", { name: t("zaloTemplates.create"), exact: true }).click();
  await expect(page.getByRole("status")).toContainText(t("zaloTemplates.created"));

  const tplCard = page
    .locator("div.rounded-lg.border.bg-card")
    .filter({ hasText: "ZNS_E2E_52" })
    .first();
  await expect(tplCard.getByText(t("zaloTemplates.active"), { exact: true })).toBeVisible();
  await tplCard.getByRole("button", { name: t("zaloTemplates.deactivate"), exact: true }).click();
  await expect(tplCard.getByText(t("zaloTemplates.inactive"), { exact: true })).toBeVisible();
  await tplCard.getByRole("button", { name: t("zaloTemplates.activate"), exact: true }).click();
  await expect(tplCard.getByText(t("zaloTemplates.active"), { exact: true })).toBeVisible();
  await checkNoHorizontalOverflow(page);

  // Candidate WITHOUT consent is blocked in ZaloCompose.
  await page.goto(`/jobs/${jobId}`);
  await page
    .getByRole("row")
    .filter({ hasText: "Ứng viên Giả Chưa Đồng Ý" })
    .getByRole("button")
    .first()
    .click();
  const drawerNoConsent = page.getByRole("dialog");
  const zaloSectionNoConsent = drawerNoConsent.getByRole("region", { name: t("zalo.title") });
  await zaloSectionNoConsent.getByRole("button", { name: t("zalo.open"), exact: true }).click();
  await expect(zaloSectionNoConsent.getByText(t("zalo.noConsent"))).toBeVisible();
  await expect(
    zaloSectionNoConsent.getByRole("button", { name: t("zalo.saveDraft"), exact: true }),
  ).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(drawerNoConsent).toHaveCount(0);

  // Candidate WITH consent: draft -> cancel, then draft -> ConfirmDialog -> sent.
  await page
    .getByRole("row")
    .filter({ hasText: "Ứng viên Giả Có Đồng Ý" })
    .getByRole("button")
    .first()
    .click();
  const drawer = page.getByRole("dialog");
  const zaloSection = drawer.getByRole("region", { name: t("zalo.title") });
  await zaloSection.getByRole("button", { name: t("zalo.open"), exact: true }).click();
  await expect(zaloSection.getByText("0900 123 456")).toBeVisible();

  // Save first draft and cancel it before sending.
  await zaloSection.getByLabel("candidate_name", { exact: true }).fill("Ứng viên Giả Huỷ");
  await zaloSection.getByLabel("time_slot", { exact: true }).fill("09:00 20/12/2026");
  await zaloSection.getByRole("button", { name: t("zalo.saveDraft"), exact: true }).click();
  await expect(zaloSection.getByText(t("zalo.draftSaved"))).toBeVisible();
  const firstItem = zaloSection.locator("li").filter({ hasText: "Ứng viên Giả Huỷ" }).first();
  await expect(firstItem.getByText(t("zalo.status.draft"), { exact: true })).toBeVisible();
  await firstItem.getByRole("button", { name: t("zalo.cancel"), exact: true }).click();
  await expect(firstItem.getByText(t("zalo.status.cancelled"), { exact: true })).toBeVisible();

  // Save second draft, preview & confirm in ConfirmDialog, verify worker delivers via stub.
  await zaloSection.getByLabel("candidate_name", { exact: true }).fill("Ứng viên Giả Gửi");
  await zaloSection.getByLabel("time_slot", { exact: true }).fill("15:30 20/12/2026");
  await zaloSection.getByRole("button", { name: t("zalo.saveDraft"), exact: true }).click();
  const secondItem = zaloSection.locator("li").filter({ hasText: "Ứng viên Giả Gửi" }).first();
  await expect(secondItem.getByText(t("zalo.status.draft"), { exact: true })).toBeVisible();

  await secondItem.getByRole("button", { name: t("zalo.sendTrigger"), exact: true }).click();
  const confirmDialog = page.getByRole("dialog", { name: t("zalo.confirmTitle") });
  await expect(confirmDialog).toBeVisible();
  await expect(confirmDialog).toContainText("84900123456");
  await expect(confirmDialog).toContainText("15:30 20/12/2026");

  const sendResp = page.waitForResponse(
    (resp) =>
      /\/api\/v1\/zalo\/messages\/[^/]+\/send$/.test(new URL(resp.url()).pathname) &&
      resp.request().method() === "POST" &&
      resp.status() === 202,
  );
  await confirmDialog.getByRole("button", { name: t("zalo.send"), exact: true }).click();
  await sendResp;
  await expect(confirmDialog).toHaveCount(0);

  const zaloOutboxFile = process.env.E2E_ZALO_OUTBOX_FILE;
  if (zaloOutboxFile) {
    await expect(secondItem.getByText(t("zalo.status.sent"), { exact: true })).toBeVisible();
    await expect
      .poll(() => {
        if (!existsSync(zaloOutboxFile)) return 0;
        const sent = JSON.parse(readFileSync(zaloOutboxFile, "utf-8")) as {
          phone: string;
          template_id: string;
          template_data: Record<string, string>;
        }[];
        return sent.filter(
          (item) =>
            item.phone === "84900123456" &&
            item.template_id === "ZNS_E2E_52" &&
            item.template_data.time_slot === "15:30 20/12/2026",
        ).length;
      })
      .toBe(1);
  }
  await checkNoHorizontalOverflow(page);

  expect(errors).toEqual([]);
});
