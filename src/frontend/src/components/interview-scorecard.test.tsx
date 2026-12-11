import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { InterviewScorecard } from "@/components/interview-scorecard";
import { RejectionReasonsCard } from "@/components/rejection-reasons-card";
import { t } from "@/i18n/vi";

const mocks = vi.hoisted(() => ({ api: vi.fn() }));
vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return { ...actual, api: mocks.api };
});
vi.mock("sonner", () => ({ toast: { success: vi.fn(), error: vi.fn() } }));

function wrap(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

beforeEach(() => {
  mocks.api.mockReset();
});

it("loads scorecards lazily on toggle and saves reviewer scorecard", async () => {
  mocks.api.mockResolvedValue({
    items: [
      {
        id: "sc-1",
        interview_id: "int-1",
        reviewer_id: "u-2",
        reviewer_name: "Trưởng nhóm giả",
        recommendation: "yes",
        overall_score: 4,
        criteria_scores: [{ criterion: "Chuyên môn", score: 4, note: "Vững" }],
        strengths: "Rõ ràng",
        concerns: null,
        is_mine: false,
        created_at: "2026-12-10T01:00:00Z",
        updated_at: "2026-12-10T01:00:00Z",
      },
    ],
    average_score: 4,
    total: 1,
  });

  wrap(<InterviewScorecard interviewId="int-1" round={1} />);
  expect(mocks.api).not.toHaveBeenCalled();

  fireEvent.click(screen.getByRole("button", { name: t("scorecard.toggleOpen") }));
  expect(await screen.findByText("Trưởng nhóm giả")).toBeVisible();
  expect(screen.getByText(`${t("scorecard.average")}: 4/5`)).toBeVisible();

  fireEvent.click(screen.getByRole("button", { name: t("scorecard.save") }));
  await waitFor(() =>
    expect(mocks.api).toHaveBeenCalledWith(
      "/interviews/int-1/scorecards/me",
      expect.objectContaining({ method: "PUT" }),
    ),
  );
});

it("loads draft rejection reasons report lazily on toggle", async () => {
  mocks.api.mockResolvedValue({
    total: 4,
    unclassified: 0,
    items: [
      { code: "missing_skills", count: 3, share: 0.75 },
      { code: "missing_experience", count: 1, share: 0.25 },
      { code: "salary_mismatch", count: 0, share: 0 },
      { code: "no_response", count: 0, share: 0 },
      { code: "hiring_unit_declined", count: 0, share: 0 },
      { code: "other", count: 0, share: 0 },
    ],
  });

  wrap(<RejectionReasonsCard params="from=2026-12-01&to=2026-12-11" scopeKey="admin" />);
  expect(mocks.api).not.toHaveBeenCalled();

  fireEvent.click(screen.getByRole("button", { name: t("reports.rejectionsOpen") }));
  expect(await screen.findByText(t("reports.rejection.missing_skills"))).toBeVisible();
  expect(screen.getByText(`${t("reports.rejectionsTotal")}: 4`)).toBeVisible();
});

it("does not render scorecard form when loading fails to prevent overwriting saved notes", async () => {
  mocks.api.mockRejectedValueOnce(new Error("network"));
  wrap(<InterviewScorecard interviewId="int-err" round={1} />);
  fireEvent.click(screen.getByRole("button", { name: t("scorecard.toggleOpen") }));
  expect(await screen.findByRole("alert")).toBeVisible();
  expect(screen.queryByRole("button", { name: t("scorecard.save") })).not.toBeInTheDocument();
});
