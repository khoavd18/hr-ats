import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeEach, expect, it, vi } from "vitest";
import { ReportDrafts } from "@/components/report-drafts";
import { api, ApiError } from "@/lib/api";
import {
  reportDraftPeriod,
  type ReportDraft,
  type ReportDraftOptions,
} from "@/lib/report-draft-types";
import { t } from "@/i18n/vi";

vi.mock("@/lib/api", async (original) => ({
  ...(await original<typeof import("@/lib/api")>()),
  api: vi.fn(),
}));
const auth = vi.hoisted(() => ({
  user: { id: "manager-a", role: "admin" } as { id: string; role: string } | null,
}));
vi.mock("@/components/auth-provider", () => ({ useAuth: () => auth }));

const makeReport = (): ReportDraft => ({
  id: "report-a",
  kind: "daily",
  from_date: "2026-12-10",
  to_date: "2026-12-11",
  as_of: "2026-12-10T10:00:00Z",
  snapshot: {
    new_cvs: 7,
    screened: 5,
    submitted: 3,
    interviews: 2,
    offers: 1,
    placements: 0,
    overdue_jobs: 4,
  },
  definition_status: "draft",
  status: "ready",
  revision: 1,
  text: "Theo dõi tiến độ các vị trí đang tuyển.",
  ai_text: "Theo dõi tiến độ các vị trí đang tuyển.",
  deliveries: [],
  created_at: "2026-12-10T10:00:00Z",
});
const options: ReportDraftOptions = {
  email_recipients: [
    { id: "manager-a", full_name: "Quản lý giả A", email: "manager-a@example.test" },
    { id: "manager-b", full_name: "Quản lý giả B", email: "manager-b@example.test" },
  ],
  telegram_enabled: true,
};
it.each([
  ["2026-12-05", "2026-12-06", "05/12/2026"],
  ["2026-12-28", "2027-01-04", "28/12/2026 – 03/01/2027"],
  ["2024-02-29", "2024-03-01", "29/02/2024"],
])(
  "shows date-only period %s to exclusive %s without adding UTC hours",
  (from_date, to_date, expected) => {
    expect(reportDraftPeriod({ from_date, to_date })).toBe(expected);
  },
);

let report: ReportDraft;
let empty: boolean;
let listError: boolean;
let saveError: boolean;

function mutations() {
  return vi.mocked(api).mock.calls.filter(([, init]) => init?.method && init.method !== "GET");
}
function show() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, gcTime: 0, refetchOnWindowFocus: false } },
  });
  return {
    client,
    ...render(<ReportDrafts />, {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>{children}</QueryClientProvider>
      ),
    }),
  };
}
async function open() {
  await userEvent.click(await screen.findByRole("button", { name: t("reportDrafts.open") }));
  return screen.findByRole("textbox", { name: t("reportDrafts.reviewText") });
}

beforeEach(() => {
  report = makeReport();
  empty = false;
  listError = false;
  saveError = false;
  auth.user = { id: "manager-a", role: "admin" };
  vi.mocked(api).mockReset();
  vi.mocked(api).mockImplementation(async (path, init) => {
    const body = init?.body ? JSON.parse(init.body as string) : {};
    if (path === "/report-drafts/options") return structuredClone(options);
    if (path === "/report-drafts" && init?.method === "POST") {
      report = { ...makeReport(), kind: body.kind, status: "pending", text: null, ai_text: null };
      empty = false;
      return structuredClone(report);
    }
    if (path.startsWith("/report-drafts?")) {
      if (listError) throw new ApiError(503, "SERVICE_UNAVAILABLE", t("api.unavailable"));
      return { items: empty ? [] : [structuredClone(report)], total: empty ? 0 : 1 };
    }
    if (path === `/report-drafts/${report.id}` && init?.method === "PATCH") {
      if (saveError) throw new ApiError(409, "REPORT_REVISION_CONFLICT", t("api.conflict"));
      report = { ...report, text: body.text, revision: report.revision + 1 };
    } else if (path.endsWith("/regenerate")) {
      report = {
        ...report,
        status: "generating",
        revision: report.revision + 1,
        text: null,
        ai_text: null,
      };
    } else if (path.endsWith("/approve")) {
      report = {
        ...report,
        status: "approved",
        approved_by: "manager-a",
        approved_at: "2026-12-10T11:00:00Z",
        approved_revision: report.revision,
        deliveries: body.email_recipient_ids.map((id: string) => ({
          id: `email-${id}`,
          channel: "email",
          recipient_id: id,
          recipient_name: id === "manager-a" ? "Quản lý giả A" : "Quản lý giả B",
          status: "queued",
        })),
      };
    } else if (path.endsWith("/retry")) {
      report = {
        ...report,
        deliveries: report.deliveries.map((delivery) =>
          delivery.id === body.delivery_id ? { ...delivery, status: "queued" } : delivery,
        ),
      };
    } else if (path !== `/report-drafts/${report.id}`) {
      throw new Error(`Unexpected request: ${path}`);
    }
    return structuredClone(report);
  });
});

it.each(["recruiter", null])("does not fetch or expose report controls for %s", (role) => {
  auth.user = role ? { id: "recruiter-a", role } : null;
  show();
  expect(api).not.toHaveBeenCalled();
  expect(screen.queryByRole("heading", { name: t("reportDrafts.title") })).not.toBeInTheDocument();
  expect(screen.queryByRole("button")).not.toBeInTheDocument();
});

it.each(["admin", "lead"])(
  "shows the immutable seven-count snapshot to %s, with self email selected and Telegram off",
  async (role) => {
    auth.user!.role = role;
    show();
    await open();
    const snapshot = screen.getByRole("region", { name: t("reportDrafts.snapshot") });
    expect(
      within(snapshot)
        .getAllByRole("definition")
        .map((element) => element.textContent),
    ).toEqual(["7", "5", "3", "2", "1", "0", "4"]);
    expect(within(snapshot).queryByRole("textbox")).not.toBeInTheDocument();
    expect(within(snapshot).getByText(t("reports.draft"))).toBeVisible();
    expect(screen.getByRole("checkbox", { name: /Quản lý giả A/ })).toBeChecked();
    expect(screen.getByRole("checkbox", { name: /Quản lý giả B/ })).not.toBeChecked();
    expect(screen.getByRole("checkbox", { name: t("reportDrafts.telegram") })).not.toBeChecked();
    expect(screen.getByRole("textbox")).toHaveAttribute("maxlength", "2000");
    expect(mutations()).toEqual([]);
  },
);

it("requires saving edits with the exact revision, then freezes the reviewed text and selected destinations for explicit approval", async () => {
  const user = userEvent.setup();
  show();
  const input = await open();
  fireEvent.change(input, { target: { value: "Cần theo dõi các lịch phỏng vấn sắp tới." } });
  expect(screen.getByRole("button", { name: t("reportDrafts.preview") })).toBeDisabled();
  expect(screen.getByText(t("reportDrafts.unsaved"))).toBeVisible();
  await user.click(screen.getByRole("button", { name: t("reportDrafts.save") }));
  await waitFor(() =>
    expect(screen.getByRole("button", { name: t("reportDrafts.preview") })).toBeEnabled(),
  );
  expect(mutations()[0]).toEqual([
    "/report-drafts/report-a",
    expect.objectContaining({
      method: "PATCH",
      body: JSON.stringify({
        expected_revision: 1,
        text: "Cần theo dõi các lịch phỏng vấn sắp tới.",
      }),
    }),
  ]);
  await user.click(screen.getByRole("checkbox", { name: /Quản lý giả B/ }));
  await user.click(screen.getByRole("checkbox", { name: t("reportDrafts.telegram") }));
  await user.click(screen.getByRole("button", { name: t("reportDrafts.preview") }));
  const dialog = screen.getByRole("dialog");
  expect(within(dialog).getByText("Quản lý giả A (manager-a@example.test)")).toBeVisible();
  expect(within(dialog).getByText("Quản lý giả B (manager-b@example.test)")).toBeVisible();
  expect(
    within(dialog).getByText(
      `${t("reportDrafts.telegram")}${t("common.separator")}${t("reportDrafts.selected")}`,
    ),
  ).toBeVisible();
  expect(
    within(dialog).getByRole("region", { name: t("reportDrafts.sendText") }),
  ).toHaveTextContent("Cần theo dõi các lịch phỏng vấn sắp tới.");
  expect(within(dialog).getByText(t("reports.draft"))).toBeVisible();
  expect(within(dialog).getAllByRole("definition")).toHaveLength(7);
  expect(mutations()).toHaveLength(1);
  await user.click(within(dialog).getByRole("button", { name: t("reportDrafts.approve") }));
  await screen.findByRole("textbox", { name: t("reportDrafts.approvedText") });
  expect(mutations()[1]).toEqual([
    "/report-drafts/report-a/approve",
    expect.objectContaining({
      method: "POST",
      body: JSON.stringify({
        expected_revision: 2,
        email_recipient_ids: ["manager-a", "manager-b"],
        send_telegram: true,
      }),
    }),
  ]);
  expect(screen.getByRole("textbox")).toHaveAttribute("readonly");
  expect(screen.queryByRole("button", { name: t("reportDrafts.save") })).not.toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: t("reportDrafts.regenerate") }),
  ).not.toBeInTheDocument();
  expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
});

it("cancels confirmation without sending and disables preview when no destination is selected", async () => {
  const user = userEvent.setup();
  show();
  await open();
  await user.click(screen.getByRole("button", { name: t("reportDrafts.preview") }));
  await user.click(
    within(screen.getByRole("dialog")).getByRole("button", { name: t("common.cancel") }),
  );
  expect(mutations()).toEqual([]);
  await user.click(screen.getByRole("checkbox", { name: /Quản lý giả A/ }));
  expect(screen.getByRole("button", { name: t("reportDrafts.preview") })).toBeDisabled();
  expect(screen.queryByRole("textbox", { name: /email/i })).not.toBeInTheDocument();
});

it("submits approval only once and keeps its frozen preview open while the request is pending", async () => {
  const user = userEvent.setup();
  show();
  await open();
  const handler = vi.mocked(api).getMockImplementation()!;
  let finish: (value: unknown) => void = () => {};
  vi.mocked(api).mockImplementation((path, init) =>
    path.endsWith("/approve")
      ? new Promise((resolve) => {
          finish = resolve;
        })
      : handler(path, init),
  );
  await user.click(screen.getByRole("button", { name: t("reportDrafts.preview") }));
  await user.dblClick(
    within(screen.getByRole("dialog")).getByRole("button", { name: t("reportDrafts.approve") }),
  );
  await user.keyboard("{Escape}");
  expect(screen.getByRole("dialog")).toBeVisible();
  expect(
    within(screen.getByRole("dialog")).getByRole("button", { name: t("common.processing") }),
  ).toBeDisabled();
  expect(mutations()).toHaveLength(1);
  finish({ ...report, status: "approved" });
  expect(
    await screen.findByRole("textbox", { name: t("reportDrafts.approvedText") }),
  ).toHaveAttribute("readonly");
});

it("closes confirmation and blocks approval if another manager changed the revision", async () => {
  const user = userEvent.setup();
  show();
  await open();
  const handler = vi.mocked(api).getMockImplementation()!;
  vi.mocked(api).mockImplementation((path, init) =>
    path.endsWith("/approve")
      ? Promise.reject(new ApiError(409, "REPORT_REVISION_CONFLICT", t("api.conflict")))
      : handler(path, init),
  );
  await user.click(screen.getByRole("button", { name: t("reportDrafts.preview") }));
  await user.click(
    within(screen.getByRole("dialog")).getByRole("button", { name: t("reportDrafts.approve") }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(t("reportDrafts.stale"));
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: t("reportDrafts.preview") })).toBeDisabled();
  expect(mutations()).toHaveLength(1);
});

it("preserves the user's edits on a stale save and requires reload before approval", async () => {
  const user = userEvent.setup();
  saveError = true;
  show();
  fireEvent.change(await open(), { target: { value: "Nhận xét đang chỉnh sửa." } });
  await user.click(screen.getByRole("button", { name: t("reportDrafts.save") }));
  expect(await screen.findByRole("alert")).toHaveTextContent(t("reportDrafts.stale"));
  expect(screen.getByRole("textbox")).toHaveValue("Nhận xét đang chỉnh sửa.");
  expect(screen.getByRole("button", { name: t("reportDrafts.preview") })).toBeDisabled();
  expect(screen.getByRole("button", { name: t("reportDrafts.save") })).toBeDisabled();
  report = { ...report, revision: 2, text: "Bản mới từ quản lý khác." };
  await user.click(screen.getByRole("button", { name: t("reportDrafts.reload") }));
  await waitFor(() => expect(screen.getByRole("textbox")).toHaveValue("Bản mới từ quản lý khác."));
  expect(screen.getByRole("button", { name: t("reportDrafts.preview") })).toBeEnabled();
  expect(mutations()).toHaveLength(1);
});

it.each(["failed", "pending", "generating"] as const)(
  "allows regenerating a %s draft at its current revision, then polls generation without exposing approval",
  async (status) => {
    report.status = status;
    report.text = null;
    report.ai_text = null;
    const user = userEvent.setup();
    const { client } = show();
    await open();
    expect(screen.getByRole("button", { name: t("reportDrafts.preview") })).toBeDisabled();
    expect(screen.getByRole("button", { name: t("reportDrafts.regenerate") })).toBeEnabled();
    if (status !== "failed") expect(screen.getByText(t("reportDrafts.waitHint"))).toBeVisible();
    await user.click(screen.getByRole("button", { name: t("reportDrafts.regenerate") }));
    await waitFor(() =>
      expect(screen.getByRole("status")).toHaveTextContent(t("reportDrafts.status.generating")),
    );
    expect(mutations()[0]).toEqual([
      "/report-drafts/report-a/regenerate",
      expect.objectContaining({ method: "POST", body: JSON.stringify({ expected_revision: 1 }) }),
    ]);
    expect(screen.getByRole("textbox")).toHaveAttribute("readonly");
    expect(screen.getByRole("button", { name: t("reportDrafts.preview") })).toBeDisabled();
    report = { ...report, status: "ready", text: "Bản gợi ý mới.", ai_text: "Bản gợi ý mới." };
    await client.invalidateQueries({ queryKey: ["report-draft"] });
    await waitFor(() => expect(screen.getByRole("textbox")).toHaveValue("Bản gợi ý mới."));
    expect(screen.getByRole("button", { name: t("reportDrafts.preview") })).toBeEnabled();
  },
);

it("shows delivery history and only offers retry for a definitive failure", async () => {
  report.status = "approved";
  report.approved_at = "2026-12-10T11:00:00Z";
  report.deliveries = [
    { id: "delivery-failed", channel: "email", recipient_name: "Quản lý giả A", status: "failed" },
    { id: "delivery-uncertain", channel: "telegram", status: "uncertain" },
    {
      id: "delivery-sending",
      channel: "email",
      recipient_name: "Quản lý giả B",
      status: "sending",
    },
    { id: "delivery-sent", channel: "email", status: "sent", sent_at: "2026-12-10T11:01:00Z" },
  ];
  const user = userEvent.setup();
  show();
  await user.click(await screen.findByRole("button", { name: t("reportDrafts.open") }));
  const history = await screen.findByRole("region", { name: t("reportDrafts.deliveries") });
  expect(within(history).getByText(t("reportDrafts.delivery.uncertain"))).toBeVisible();
  expect(within(history).getAllByRole("button")).toHaveLength(1);
  await user.click(within(history).getByRole("button", { name: t("reportDrafts.retryDelivery") }));
  await waitFor(() =>
    expect(
      screen.queryByRole("button", { name: t("reportDrafts.retryDelivery") }),
    ).not.toBeInTheDocument(),
  );
  expect(mutations()[0]).toEqual([
    "/report-drafts/report-a/retry",
    expect.objectContaining({ body: JSON.stringify({ delivery_id: "delivery-failed" }) }),
  ]);
  expect(screen.getByRole("textbox")).toHaveAttribute("readonly");
});

it("shows loading, safe errors with retry, and an empty list before creating a dated weekly draft", async () => {
  const user = userEvent.setup();
  empty = true;
  listError = true;
  show();
  expect(screen.getByRole("status")).toHaveTextContent(t("common.loading"));
  expect(await screen.findByRole("alert")).toHaveTextContent(t("api.unavailable"));
  listError = false;
  await user.click(screen.getByRole("button", { name: t("common.retry") }));
  await screen.findByText(t("reportDrafts.empty"));
  await user.selectOptions(
    screen.getByRole("combobox", { name: t("reportDrafts.kind") }),
    "weekly",
  );
  fireEvent.change(screen.getByLabelText(t("reportDrafts.date")), {
    target: { value: "2026-12-07" },
  });
  await user.click(screen.getByRole("button", { name: t("reportDrafts.create") }));
  await screen.findByRole("textbox", { name: t("reportDrafts.reviewText") });
  expect(mutations()[0]).toEqual([
    "/report-drafts",
    expect.objectContaining({
      method: "POST",
      body: JSON.stringify({ kind: "weekly", report_date: "2026-12-07" }),
    }),
  ]);
  expect(screen.getByRole("textbox")).toHaveAttribute("readonly");
  expect(screen.getByRole("button", { name: t("reportDrafts.preview") })).toBeDisabled();
});

it("clears draft edits and destinations immediately on role or user change and aborts an outstanding save", async () => {
  const user = userEvent.setup();
  const { rerender } = show();
  fireEvent.change(await open(), { target: { value: "Nhận xét chưa lưu của người A." } });
  const handler = vi.mocked(api).getMockImplementation()!;
  let finish: (value: unknown) => void = () => {};
  let signal: AbortSignal | undefined;
  vi.mocked(api).mockImplementation((path, init) => {
    if (init?.method === "PATCH") {
      signal = init.signal as AbortSignal;
      return new Promise((resolve) => {
        finish = resolve;
      });
    }
    return handler(path, init);
  });
  await user.click(screen.getByRole("button", { name: t("reportDrafts.save") }));
  auth.user = { id: "manager-a", role: "recruiter" };
  rerender(<ReportDrafts />);
  expect(signal?.aborted).toBe(true);
  expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
  finish({ ...report, revision: 2, text: "Nhận xét chưa lưu của người A." });
  auth.user = { id: "manager-b", role: "lead" };
  rerender(<ReportDrafts />);
  await open();
  expect(screen.getByRole("textbox")).toHaveValue(makeReport().text);
  expect(screen.getByRole("checkbox", { name: /Quản lý giả B/ })).toBeChecked();
  expect(screen.getByRole("checkbox", { name: /Quản lý giả A/ })).not.toBeChecked();
  expect(mutations()).toHaveLength(1);
});

it("requests every selected history page from the API", async () => {
  const user = userEvent.setup();
  const handler = vi.mocked(api).getMockImplementation()!;
  vi.mocked(api).mockImplementation((path, init) =>
    path.startsWith("/report-drafts?")
      ? Promise.resolve({ items: [report], total: 21 })
      : handler(path, init),
  );
  show();
  const next = await screen.findByRole("button", { name: t("common.next") });
  expect(screen.getByRole("button", { name: t("common.previous") })).toBeDisabled();
  await user.click(next);
  await waitFor(() =>
    expect(api).toHaveBeenCalledWith("/report-drafts?page=2&page_size=20", expect.any(Object)),
  );
  await waitFor(() =>
    expect(screen.getByRole("button", { name: t("common.next") })).toBeDisabled(),
  );
});
