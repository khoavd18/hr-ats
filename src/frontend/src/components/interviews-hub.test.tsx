import type { ReactElement } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { InterviewsHub } from "@/components/interviews-hub";
import { t } from "@/i18n/vi";
import { api } from "@/lib/api";

vi.mock("@/lib/api", () => ({
  api: vi.fn(),
  ApiError: class ApiError extends Error {
    code = "ERROR";
    status = 400;
  },
}));

vi.mock("@/components/candidate-profile", () => ({
  CandidateProfile: ({ applicationId }: { applicationId: string }) => (
    <div data-testid="mock-profile">{applicationId}</div>
  ),
}));

vi.mock("@/components/interview-scorecard", () => ({
  InterviewScorecard: ({ interviewId, round }: { interviewId: string; round: number }) => (
    <div data-testid={`mock-scorecard-${interviewId}`}>{round}</div>
  ),
}));

function renderWithQuery(ui: ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

const sampleResponse = {
  items: [
    {
      id: "int-1",
      application_id: "app-1",
      round: 1,
      scheduled_at: "2026-12-15T02:00:00Z",
      duration_minutes: 60,
      location_or_link: "https://zoom.example.invalid/j/123",
      interviewers: ["Trưởng nhóm An", "Chị Hoa"],
      result: "pending" as const,
      feedback: null,
      updated_at: "2026-12-13T00:00:00Z",
      calendar_revision: 1,
      candidate_name: "Nguyễn Minh Giả",
      job_id: "job-1",
      job_title: "Kỹ sư Backend Python",
      owner_id: "u-1",
      owner_name: "HR Tuyển Dụng",
      scorecard_count: 2,
      calendar_meeting_url: "https://meet.google.com/abc-defg-hij",
      has_conflict: true,
    },
  ],
  total: 1,
  conflict_count: 1,
};

describe("InterviewsHub", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders agenda items, conflict alert, safe meeting links, filters, profile drawer and ICS download", async () => {
    const origCreate = URL.createObjectURL;
    const origRevoke = URL.revokeObjectURL;
    const createObjectURL = vi.fn(() => "blob:ics-mock");
    const revokeObjectURL = vi.fn();
    Object.defineProperty(URL, "createObjectURL", { value: createObjectURL, configurable: true });
    Object.defineProperty(URL, "revokeObjectURL", { value: revokeObjectURL, configurable: true });

    try {
      vi.mocked(api).mockImplementation(async (path: string) => {
        if (path.startsWith("/jobs?")) {
          return {
            items: [{ id: "job-1", title: "Kỹ sư Backend Python" }],
            total: 1,
          };
        }
        if (path === "/interviews/int-1/ics") {
          return new Blob(["BEGIN:VCALENDAR"], { type: "text/calendar" });
        }
        if (path.startsWith("/interviews?")) {
          return sampleResponse;
        }
        throw new Error(`Unexpected path: ${path}`);
      });

      renderWithQuery(<InterviewsHub />);

      expect(await screen.findByText("Nguyễn Minh Giả")).toBeInTheDocument();
      expect(screen.getByText(t("interviews.conflictBadge"))).toBeInTheDocument();
      expect(
        screen.getByText(t("interviews.conflictBanner").replace("{count}", "1")),
      ).toBeInTheDocument();
      expect(screen.getByText("09:00 – 10:00")).toBeInTheDocument();
      expect(
        screen.getByText(t("interviews.scorecardsCount").replace("{count}", "2")),
      ).toBeInTheDocument();
      expect(screen.getByRole("link", { name: t("interviews.openMeet") })).toHaveAttribute(
        "href",
        "https://meet.google.com/abc-defg-hij",
      );
      expect(screen.getByRole("link", { name: t("interviews.openLink") })).toHaveAttribute(
        "href",
        "https://zoom.example.invalid/j/123",
      );
      expect(screen.getByTestId("mock-scorecard-int-1")).toBeInTheDocument();

      // Switch scope to "Tất cả lịch" and filter by result=pass.
      fireEvent.click(screen.getByRole("button", { name: t("interviews.scope.all") }));
      fireEvent.change(screen.getByLabelText(t("interviews.resultFilter")), {
        target: { value: "pass" },
      });
      await waitFor(() => {
        expect(vi.mocked(api)).toHaveBeenCalledWith(
          expect.stringMatching(/^\/interviews\?.*mine=false.*result=pass/),
          expect.any(Object),
        );
      });

      // Download .ics calendar file cleanly (wait for filtered query to settle).
      const icsBtn = await screen.findByRole("button", { name: t("recruitment.downloadIcs") });
      fireEvent.click(icsBtn);
      await waitFor(() => {
        expect(vi.mocked(api)).toHaveBeenCalledWith("/interviews/int-1/ics", {
          responseType: "blob",
        });
        expect(revokeObjectURL).toHaveBeenCalledWith("blob:ics-mock");
      });

      // Open CandidateProfile drawer.
      const viewBtn = await screen.findByRole("button", { name: t("interviews.viewProfile") });
      fireEvent.click(viewBtn);
      expect(await screen.findByTestId("mock-profile")).toHaveTextContent("app-1");
    } finally {
      Object.defineProperty(URL, "createObjectURL", { value: origCreate, configurable: true });
      Object.defineProperty(URL, "revokeObjectURL", { value: origRevoke, configurable: true });
    }
  });

  it("renders empty state and resets filters", async () => {
    vi.mocked(api).mockImplementation(async (path: string) => {
      if (path.startsWith("/jobs?")) return { items: [], total: 0 };
      if (path.startsWith("/interviews?")) return { items: [], total: 0, conflict_count: 0 };
      throw new Error(`Unexpected path: ${path}`);
    });

    renderWithQuery(<InterviewsHub />);

    expect(await screen.findByText(t("interviews.emptyTitle"))).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(t("interviews.searchLabel")), {
      target: { value: "Không tồn tại" },
    });
    const resetBtn = await screen.findByRole("button", { name: t("interviews.resetFilters") });
    fireEvent.click(resetBtn);
    expect(screen.getByLabelText(t("interviews.searchLabel"))).toHaveValue("");
  });
});
