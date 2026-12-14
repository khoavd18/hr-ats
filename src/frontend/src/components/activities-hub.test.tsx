import type { ReactElement } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ActivitiesHub } from "@/components/activities-hub";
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

function renderWithQuery(ui: ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

const sampleFeed = {
  items: [
    {
      id: "act-1",
      type: "stage_changed" as const,
      occurred_at: "2026-12-13T04:30:00Z",
      actor_id: "u-1",
      actor_name: "HR Lan",
      job_id: "job-1",
      job_title: "Kỹ sư Backend",
      application_id: "app-1",
      candidate_name: "Nguyễn Văn Giả",
      meta: {
        from_stage: "screening" as const,
        to_stage: "submitted" as const,
        is_undo: true,
        verdict: null,
        corrected_level: null,
        ai_level: null,
        is_merge: false,
      },
    },
    {
      id: "act-2",
      type: "ai_scored" as const,
      occurred_at: "2026-12-13T03:00:00Z",
      actor_id: null,
      actor_name: null,
      job_id: "job-1",
      job_title: "Kỹ sư Backend",
      application_id: "app-1",
      candidate_name: "Nguyễn Văn Giả",
      meta: {
        from_stage: null,
        to_stage: null,
        is_undo: false,
        verdict: null,
        corrected_level: null,
        ai_level: "high" as const,
        is_merge: false,
      },
    },
  ],
  total: 2,
  type_counts: {
    stage_changed: 1,
    ai_scored: 1,
  },
};

describe("ActivitiesHub", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders grouped Vietnamese timeline, filters by type/mine, and opens CandidateProfile drawer", async () => {
    vi.mocked(api).mockImplementation(async (path: string) => {
      if (path.startsWith("/jobs?")) {
        return { items: [{ id: "job-1", title: "Kỹ sư Backend" }], total: 1 };
      }
      if (path === "/jobs/options") {
        return { users: [{ id: "u-1", name: "HR Lan" }] };
      }
      if (path.startsWith("/activities?")) {
        return sampleFeed;
      }
      throw new Error(`Unexpected request: ${path}`);
    });

    renderWithQuery(<ActivitiesHub />);

    expect(
      await screen.findByText(
        t("activities.stageTransition")
          .replace("{from}", t("stage.screening"))
          .replace("{to}", t("stage.submitted")),
      ),
    ).toBeInTheDocument();
    expect(screen.getByText(t("activities.undoBadge"))).toBeInTheDocument();
    expect(
      screen.getByText(t("activities.scoredLevel").replace("{level}", t("ai.high"))),
    ).toBeInTheDocument();
    expect(
      screen.getByText(`${t("activities.actorPrefix")} ${t("activities.systemActor")}`),
    ).toBeInTheDocument();

    // Quick type pill filters API query by type=stage_changed.
    fireEvent.click(
      screen.getByRole("button", { name: `${t("profile.activity.stage_changed")} (1)` }),
    );
    await waitFor(() => {
      expect(vi.mocked(api)).toHaveBeenCalledWith(
        expect.stringContaining("type=stage_changed"),
        expect.anything(),
      );
    });

    // Switching to "Hoạt động của tôi" passes mine=true and disables actor select.
    fireEvent.click(screen.getByRole("button", { name: t("activities.scopeMine") }));
    await waitFor(() => {
      expect(vi.mocked(api)).toHaveBeenCalledWith(
        expect.stringContaining("mine=true"),
        expect.anything(),
      );
    });
    expect(screen.getByLabelText(t("activities.actorFilter"))).toBeDisabled();

    // Open CandidateProfile drawer from timeline item.
    const viewButtons = await screen.findAllByRole("button", {
      name: t("interviews.viewProfile"),
    });
    fireEvent.click(viewButtons[0]);
    expect(await screen.findByTestId("mock-profile")).toHaveTextContent("app-1");
  });
});
