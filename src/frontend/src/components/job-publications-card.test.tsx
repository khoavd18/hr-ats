import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { JobPublicationsCard } from "@/components/job-publications-card";
import { t } from "@/i18n/vi";
import { api } from "@/lib/api";

const authState = { role: "lead" as "admin" | "lead" | "recruiter" };

vi.mock("@/components/auth-provider", () => ({
  useOptionalAuth: () => ({ user: { role: authState.role } }),
}));

vi.mock("@/lib/api", async (original) => ({
  ...(await original<typeof import("@/lib/api")>()),
  api: vi.fn(),
}));

function renderCard(jobStatus: "open" | "closed" = "open") {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <JobPublicationsCard jobId="job-1" jobStatus={jobStatus} />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.mocked(api).mockReset();
  authState.role = "lead";
});

it("hides publishing controls from recruiters without calling API", () => {
  authState.role = "recruiter";
  const { container } = renderCard();
  expect(container).toBeEmptyDOMElement();
  expect(api).not.toHaveBeenCalled();
});

it("loads lazily on click and requires confirmation before publishing", async () => {
  const user = userEvent.setup();
  vi.mocked(api).mockImplementation(async (path, init) => {
    if (path === "/jobs/job-1/publications") {
      return {
        enabled: true,
        items: [
          {
            channel: "webhook",
            status: "not_published",
            action: "publish",
            revision: 0,
            synced_revision: 0,
            external_id: null,
            external_url: null,
            last_error_code: null,
            requested_at: null,
            synced_at: null,
          },
          {
            channel: "linkedin",
            status: "published",
            action: "publish",
            revision: 1,
            synced_revision: 1,
            external_id: "li-1",
            external_url: "javascript:alert(1)",
            last_error_code: null,
            requested_at: null,
            synced_at: null,
          },
          {
            channel: "facebook",
            status: "not_published",
            action: "publish",
            revision: 0,
            synced_revision: 0,
            external_id: null,
            external_url: null,
            last_error_code: null,
            requested_at: null,
            synced_at: null,
          },
        ],
      };
    }
    if (path === "/jobs/job-1/publications/webhook/publish" && init?.method === "POST") {
      return {
        channel: "webhook",
        status: "pending",
        action: "publish",
        revision: 1,
        synced_revision: 0,
        external_id: null,
        external_url: null,
        last_error_code: null,
        requested_at: "2026-12-11T00:00:00Z",
        synced_at: null,
      };
    }
    throw new Error(`Unexpected call: ${path}`);
  });

  renderCard("open");
  expect(api).not.toHaveBeenCalled();

  await user.click(screen.getByRole("button", { name: t("publications.open") }));
  await waitFor(() => expect(screen.getByText(t("publications.channel.webhook"))).toBeVisible());
  // Reject unsafe javascript: external URL in UI link guard.
  expect(screen.queryByRole("link", { name: t("publications.viewPost") })).toBeNull();

  const publishButtons = screen.getAllByRole("button", { name: t("publications.publish") });
  await user.click(publishButtons[0]);
  expect(screen.getByText(t("publications.confirmPublishTitle"))).toBeVisible();
  expect(api).toHaveBeenCalledTimes(1);

  const dialogButtons = screen.getAllByRole("button", { name: t("publications.publish") });
  await user.click(dialogButtons[dialogButtons.length - 1]);
  await waitFor(() =>
    expect(api).toHaveBeenCalledWith("/jobs/job-1/publications/webhook/publish", {
      method: "POST",
    }),
  );
  expect(screen.getByText(t("publications.queued"))).toBeVisible();
});
