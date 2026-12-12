import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { InboundSourcesCard } from "@/components/inbound-sources-card";
import { JobDetail } from "@/components/job-detail";
import { RejectionReasonsCard } from "@/components/rejection-reasons-card";
import { t } from "@/i18n/vi";
import { api, ApiError } from "@/lib/api";
import type { RankedApplication, Ranking } from "@/lib/ranking-types";

const routerPush = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: routerPush }) }));
vi.mock("@/lib/api", async (original) => ({
  ...(await original<typeof import("@/lib/api")>()),
  api: vi.fn(),
}));

const counts = { high: 1, medium: 1, low: 0, insufficient: 0, pending: 0, running: 0, failed: 0 };
const rows: RankedApplication[] = [
  {
    id: "app-1",
    candidate_id: "cand-1",
    candidate_name: "Ứng viên Email Giả",
    skills: ["python"],
    years_experience: "4.0",
    stage: "new",
    ai_status: "done",
    ai_level: "high",
    source: "email",
    created_at: "2026-12-10T01:00:00Z",
  },
  {
    id: "app-2",
    candidate_id: "cand-2",
    candidate_name: "Ứng viên Upload Giả",
    skills: ["sql"],
    years_experience: "2.0",
    stage: "hired",
    ai_status: "done",
    ai_level: "medium",
    source: "upload",
    created_at: "2026-12-10T02:00:00Z",
  },
];
const ranking: Ranking = { items: rows, total: 2, ai_counts: counts };

function wrap(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

beforeEach(() => {
  routerPush.mockReset();
  vi.mocked(api).mockReset();
});

describe("T53 HR Productivity UI", () => {
  it("clones a Job and redirects to the cloned draft edit page", async () => {
    vi.mocked(api).mockImplementation(async (path, init) => {
      if (path === "/jobs/job-1") {
        return {
          id: "job-1",
          title: "Kỹ sư giả",
          hiring_unit_name: "Đơn vị giả",
          owner_name: "HR giả",
          description: "Mô tả giả",
          must_have: ["Python"],
          nice_to_have: [],
          status: "open",
        };
      }
      if (path.startsWith("/jobs/job-1/applications")) return ranking;
      if (path === "/jobs/job-1/clone" && init?.method === "POST") {
        return { id: "job-copy-99", title: "Kỹ sư giả (Bản sao)", status: "draft" };
      }
      throw new Error(`Unexpected path: ${path}`);
    });

    wrap(<JobDetail jobId="job-1" />);
    const cloneBtn = await screen.findByRole("button", { name: t("jobs.clone") });
    await userEvent.click(cloneBtn);

    await waitFor(() => expect(routerPush).toHaveBeenCalledWith("/jobs/job-copy-99/edit"));
  });

  it("filters Job candidates by source, bulk-rejects with required reason and supports bulk undo", async () => {
    vi.mocked(api).mockImplementation(async (path, init) => {
      if (path === "/jobs/job-1") {
        return {
          id: "job-1",
          title: "Kỹ sư giả",
          hiring_unit_name: "Đơn vị giả",
          owner_name: "HR giả",
          description: "Mô tả giả",
          must_have: ["Python"],
          nice_to_have: [],
          status: "open",
        };
      }
      if (path.startsWith("/jobs/job-1/applications?")) return ranking;
      if (path === "/jobs/job-1/applications/bulk-move" && init?.method === "POST") {
        return {
          succeeded: [{ application_id: "app-1", from_stage: "new", to_stage: "rejected" }],
          failed: [{ application_id: "app-2", code: "INVALID_STAGE_TRANSITION" }],
        };
      }
      if (path === "/jobs/job-1/applications/bulk-undo" && init?.method === "POST") {
        return {
          succeeded: [{ application_id: "app-1", from_stage: "rejected", to_stage: "new" }],
          failed: [],
        };
      }
      throw new Error(`Unexpected path: ${path}`);
    });

    wrap(<JobDetail jobId="job-1" />);
    await screen.findByRole("button", { name: rows[0].candidate_name });

    // Source filter sends ?source=email to the API.
    await userEvent.selectOptions(screen.getByLabelText(t("bank.source")), "email");
    await waitFor(() =>
      expect(api).toHaveBeenCalledWith(expect.stringContaining("source=email"), expect.anything()),
    );

    // Select both rows via checkboxes without opening the candidate drawer.
    await userEvent.click(screen.getByLabelText(t("bulk.selectAll")));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(screen.getByText(t("bulk.selected").replace("{count}", "2"))).toBeVisible();

    // Selecting rejected requires picking a standard reason inside the dialog.
    await userEvent.selectOptions(screen.getByLabelText(t("bulk.targetStage")), "rejected");
    await userEvent.click(screen.getByRole("button", { name: t("bulk.apply") }));
    const dialog = screen.getByRole("dialog", { name: t("bulk.rejectTitle") });
    const confirmBtn = within(dialog).getByRole("button", { name: t("bulk.confirmReject") });
    expect(confirmBtn).toBeDisabled();
    await userEvent.selectOptions(within(dialog).getByLabelText(t("pipeline.reason")), "skills");
    expect(confirmBtn).toBeEnabled();
    await userEvent.click(confirmBtn);

    await waitFor(() =>
      expect(api).toHaveBeenCalledWith(
        "/jobs/job-1/applications/bulk-move",
        expect.objectContaining({
          method: "POST",
          body: JSON.stringify({
            application_ids: ["app-1", "app-2"],
            to_stage: "rejected",
            rejected_reason: t("pipeline.reason.skills"),
          }),
        }),
      ),
    );
    expect(await screen.findByRole("status")).toHaveTextContent(
      t("bulk.movedPartial")
        .replace("{moved}", "1")
        .replace("{stage}", t("stage.rejected"))
        .replace("{failed}", "1"),
    );

    // Bulk undo sends only the succeeded application IDs.
    await userEvent.click(screen.getByRole("button", { name: t("bulk.undo") }));
    await waitFor(() =>
      expect(api).toHaveBeenCalledWith(
        "/jobs/job-1/applications/bulk-undo",
        expect.objectContaining({
          method: "POST",
          body: JSON.stringify({ application_ids: ["app-1"] }),
        }),
      ),
    );
    expect(await screen.findByRole("status")).toHaveTextContent(
      t("bulk.undone").replace("{count}", "1"),
    );
  });

  it("downloads Excel workbooks from RejectionReasonsCard and InboundSourcesCard", async () => {
    const downloads: string[] = [];
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (
      this: HTMLAnchorElement,
    ) {
      downloads.push(this.download);
    });
    vi.stubGlobal("URL", {
      createObjectURL: vi.fn(() => "blob:report-export"),
      revokeObjectURL: vi.fn(),
    });
    vi.mocked(api).mockImplementation(async (path) => {
      if (path.startsWith("/reports/rejections?")) {
        return {
          total: 2,
          unclassified: 0,
          items: [{ code: "missing_skills", count: 2, share: 1 }],
        };
      }
      if (path.startsWith("/reports/rejections/export.xlsx?")) return new Blob(["rej-xlsx"]);
      if (path.startsWith("/reports/sources?")) {
        return {
          total_processed: 3,
          total_ignored: 0,
          items: [{ channel: "topcv", processed: 3, ignored: 0, share: 1 }],
        };
      }
      if (path.startsWith("/reports/sources/export.xlsx?")) {
        throw new ApiError(500, "INTERNAL_ERROR", t("api.unknown"));
      }
      throw new Error(`Unexpected path: ${path}`);
    });

    try {
      wrap(
        <>
          <RejectionReasonsCard params="from=2026-12-01&to=2026-12-31" scopeKey="admin" />
          <InboundSourcesCard fromDate="2026-12-01" toDate="2026-12-31" scopeKey="admin" />
        </>,
      );

      await userEvent.click(screen.getByRole("button", { name: t("reports.rejectionsOpen") }));
      await userEvent.click(
        await screen.findByRole("button", { name: t("reports.rejectionsExport") }),
      );
      await waitFor(() => expect(downloads).toContain("ly-do-tu-choi-2026-12-01-2026-12-31.xlsx"));

      await userEvent.click(screen.getByRole("button", { name: t("reports.sourcesOpen") }));
      await userEvent.click(
        await screen.findByRole("button", { name: t("reports.sourcesExport") }),
      );
      expect(await screen.findByRole("alert")).toHaveTextContent(t("reports.exportError"));
    } finally {
      click.mockRestore();
      vi.unstubAllGlobals();
    }
  });
});
