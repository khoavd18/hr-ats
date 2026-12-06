import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { InterviewCalendar, type CalendarStatus } from "@/components/interview-calendar";
import { api } from "@/lib/api";
import { t } from "@/i18n/vi";

vi.mock("@/lib/api", async (original) => ({
  ...(await original<typeof import("@/lib/api")>()),
  api: vi.fn(),
}));

function show(data: CalendarStatus) {
  vi.mocked(api).mockResolvedValue(data);
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <InterviewCalendar id="synthetic-interview" revision={1} />
    </QueryClientProvider>,
  );
}

beforeEach(() => vi.mocked(api).mockReset());

it("explains disabled calendar without offering a send action", async () => {
  show({ status: "disabled", meeting_url: null, revision: 1 });
  expect(await screen.findByText(t("calendar.status.disabled"))).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: t("calendar.retry") })).not.toBeInTheDocument();
});

it("retries a failed synchronization and prevents repeat clicks while pending", async () => {
  const user = userEvent.setup();
  show({ status: "failed", meeting_url: null, revision: 1 });
  const button = await screen.findByRole("button", { name: t("calendar.retry") });
  vi.mocked(api).mockResolvedValue({ status: "pending", meeting_url: null, revision: 2 });
  await user.click(button);
  await waitFor(() =>
    expect(api).toHaveBeenCalledWith("/interviews/synthetic-interview/calendar/retry", {
      method: "POST",
    }),
  );
  expect(await screen.findByText(t("calendar.status.pending"))).toBeInTheDocument();
  expect(button).toBeDisabled();
});

it("opens only an approved Google Meet URL", async () => {
  show({ status: "synced", meeting_url: "https://meet.google.com/aaa-bbbb-ccc", revision: 1 });
  const link = await screen.findByRole("link", { name: t("calendar.openMeet") });
  expect(link).toHaveAttribute("href", "https://meet.google.com/aaa-bbbb-ccc");
  expect(link).toHaveAttribute("rel", "noopener noreferrer");
});

it("does not render an untrusted meeting URL", async () => {
  show({ status: "synced", meeting_url: "javascript:alert(1)", revision: 1 });
  await screen.findByText(t("calendar.status.synced"));
  expect(screen.queryByRole("link")).not.toBeInTheDocument();
});
