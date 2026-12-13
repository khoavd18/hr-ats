import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { OperationsSettings } from "@/components/operations-settings";
import { t } from "@/i18n/vi";

const mocks = vi.hoisted(() => ({
  api: vi.fn(),
  user: {
    id: "00000000-0000-0000-0000-000000000001",
    email: "admin@example.invalid",
    full_name: "Quản trị giả",
    role: "admin",
  },
}));

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return { ...actual, api: mocks.api };
});
vi.mock("@/components/auth-provider", () => ({
  useAuth: () => ({ user: mocks.user }),
}));

function renderOps() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <OperationsSettings />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  mocks.api.mockReset();
  mocks.user.role = "admin";
  mocks.api.mockResolvedValue({
    window_days: 30,
    generated_at: "2026-12-10T10:00:00Z",
    pricing_configured: false,
    queues: { available: true, ai: 3, email: 1, default: 0 },
    cv_pipeline: {
      pending: 2,
      running: 1,
      needs_review: 1,
      done_in_window: 9,
      failed_in_window: 1,
      failure_rate: 0.1,
    },
    email_pipeline: { queued: 1, sent_in_window: 12, failed_in_window: 0 },
    webhooks: { pending: 0, delivered_in_window: 8, failed_in_window: 1 },
    ai_summary: {
      total_calls: 15,
      ok_calls: 14,
      failed_calls: 1,
      total_input_tokens: 12000,
      total_output_tokens: 3000,
      avg_duration_ms: 420.5,
      estimated_cost_usd: null,
    },
    ai_by_model: [
      {
        task: "parse_cv",
        provider: "anthropic",
        model: "approved-model-v1",
        calls: 15,
        failed_calls: 1,
        input_tokens: 12000,
        output_tokens: 3000,
        avg_duration_ms: 420.5,
        estimated_cost_usd: null,
      },
    ],
    ai_by_job: [
      {
        job_id: "00000000-0000-0000-0000-000000000010",
        job_title: "Kỹ sư Backend",
        calls: 10,
        input_tokens: 8000,
        output_tokens: 2000,
        estimated_cost_usd: null,
      },
    ],
  });
});

it("renders queues, pipelines, AI usage tables and switches period window", async () => {
  renderOps();
  expect(await screen.findByText("approved-model-v1")).toBeVisible();
  expect(screen.getByText("Kỹ sư Backend")).toBeVisible();
  expect(screen.getAllByText(t("ops.aiCostUnconfigured")).length).toBeGreaterThanOrEqual(1);

  fireEvent.change(screen.getByLabelText(t("ops.windowLabel")), { target: { value: "7" } });
  await waitFor(() =>
    expect(mocks.api).toHaveBeenCalledWith("/settings/operations?days=7", expect.anything()),
  );
});

it("shows safe alert when Redis queue status is unavailable and hides for non-admin", async () => {
  mocks.api.mockResolvedValueOnce({
    window_days: 30,
    generated_at: "2026-12-10T10:00:00Z",
    pricing_configured: true,
    queues: { available: false, ai: null, email: null, default: null },
    cv_pipeline: {
      pending: 0,
      running: 0,
      needs_review: 0,
      done_in_window: 0,
      failed_in_window: 0,
      failure_rate: null,
    },
    email_pipeline: { queued: 0, sent_in_window: 0, failed_in_window: 0 },
    webhooks: { pending: 0, delivered_in_window: 0, failed_in_window: 0 },
    ai_summary: {
      total_calls: 0,
      ok_calls: 0,
      failed_calls: 0,
      total_input_tokens: 0,
      total_output_tokens: 0,
      avg_duration_ms: null,
      estimated_cost_usd: 0,
    },
    ai_by_model: [],
    ai_by_job: [],
  });
  renderOps();
  expect(await screen.findByRole("alert")).toHaveTextContent(t("ops.queuesUnavailable"));

  mocks.user.role = "lead";
  const { container } = renderOps();
  expect(container).toBeEmptyDOMElement();
});

it("probes SMTP, IMAP and Zalo connections on explicit admin click without exposing technical jargon", async () => {
  mocks.api.mockImplementation(async (path: string, init?: { method?: string }) => {
    if (path.startsWith("/settings/operations?")) {
      return {
        window_days: 30,
        generated_at: "2026-12-10T10:00:00Z",
        pricing_configured: false,
        queues: { available: true, ai: 0, email: 0, default: 0 },
        cv_pipeline: {
          pending: 0,
          running: 0,
          needs_review: 0,
          done_in_window: 0,
          failed_in_window: 0,
          failure_rate: null,
        },
        email_pipeline: { queued: 0, sent_in_window: 0, failed_in_window: 0 },
        webhooks: { pending: 0, delivered_in_window: 0, failed_in_window: 0 },
        ai_summary: {
          total_calls: 0,
          ok_calls: 0,
          failed_calls: 0,
          total_input_tokens: 0,
          total_output_tokens: 0,
          avg_duration_ms: null,
          estimated_cost_usd: null,
        },
        ai_by_model: [],
        ai_by_job: [],
      };
    }
    if (path === "/settings/operations/connections/smtp/test" && init?.method === "POST") {
      return {
        target: "smtp",
        status: "ok",
        code: "SMTP_OK",
        auth_mode: "google_oauth2",
        duration_ms: 42,
        checked_at: "2026-12-13T03:00:00Z",
      };
    }
    if (path === "/settings/operations/connections/imap/test" && init?.method === "POST") {
      return {
        target: "imap",
        status: "disabled",
        code: "IMAP_DISABLED",
        auth_mode: "disabled",
        duration_ms: 1,
        checked_at: "2026-12-13T03:00:01Z",
      };
    }
    if (path === "/settings/operations/connections/zalo/test" && init?.method === "POST") {
      return {
        target: "zalo",
        status: "error",
        code: "ZALO_OAUTH_FAILED",
        auth_mode: "zalo_oa_v4",
        duration_ms: 95,
        checked_at: "2026-12-13T03:00:02Z",
      };
    }
    throw new Error(`Unexpected path: ${path}`);
  });

  const { container } = renderOps();
  const buttons = await screen.findAllByRole("button", { name: t("ops.connTest") });
  expect(buttons).toHaveLength(3);

  fireEvent.click(buttons[0]);
  expect(await screen.findByText(t("ops.connCode.SMTP_OK"))).toBeVisible();
  expect(screen.getByText(t("ops.connStatus.ok"))).toBeVisible();

  fireEvent.click(buttons[1]);
  expect(await screen.findByText(t("ops.connCode.IMAP_DISABLED"))).toBeVisible();

  fireEvent.click(buttons[2]);
  expect(await screen.findByText(t("ops.connCode.ZALO_OAUTH_FAILED"))).toBeVisible();
  expect(screen.getByText(t("ops.connStatus.error"))).toBeVisible();

  const text = container.textContent ?? "";
  for (const jargon of ["LLM", "prompt", "JSON", "embedding", "Redis"]) {
    expect(text).not.toContain(jargon);
  }
});
