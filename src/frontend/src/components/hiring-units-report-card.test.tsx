import type { ReactElement } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { HiringUnitsReportCard } from "@/components/hiring-units-report-card";
import { t } from "@/i18n/vi";
import { api } from "@/lib/api";
import { auditActionLabels } from "@/lib/audit-actions";

vi.mock("@/lib/api", () => ({
  api: vi.fn(),
  ApiError: class ApiError extends Error {
    code = "ERROR";
    status = 400;
  },
}));

function renderWithQuery(ui: ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

describe("HiringUnitsReportCard & Audit Log localization", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("loads lazily on click, displays unit KPIs, and exports Excel workbook", async () => {
    const origCreate = URL.createObjectURL;
    const origRevoke = URL.revokeObjectURL;
    const createObjectURL = vi.fn(() => "blob:units-xlsx");
    const revokeObjectURL = vi.fn();
    Object.defineProperty(URL, "createObjectURL", { value: createObjectURL, configurable: true });
    Object.defineProperty(URL, "revokeObjectURL", { value: revokeObjectURL, configurable: true });

    try {
      vi.mocked(api).mockImplementation(async (path: string) => {
        if (path.startsWith("/reports/hiring-units?")) {
          return {
            items: [
              {
                hiring_unit_id: "unit-1",
                hiring_unit_name: "Khách hàng Alpha",
                kind: "client",
                is_active: true,
                open_jobs: 2,
                total_jobs: 3,
                new_cvs: 15,
                submitted: 8,
                interviews: 4,
                offers: 2,
                placements: 1,
                interview_to_offer_rate: 0.5,
                placement_revenue: { amount: 25000000, known_count: 1, missing_count: 0 },
              },
              {
                hiring_unit_id: "unit-2",
                hiring_unit_name: "Phòng Vận hành Cũ",
                kind: "department",
                is_active: false,
                open_jobs: 0,
                total_jobs: 1,
                new_cvs: 0,
                submitted: 0,
                interviews: 0,
                offers: 0,
                placements: 0,
                interview_to_offer_rate: null,
                placement_revenue: { amount: null, known_count: 0, missing_count: 0 },
              },
            ],
          };
        }
        if (path.startsWith("/reports/hiring-units/export.xlsx?")) {
          return new Blob(["xlsx"], {
            type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
          });
        }
        throw new Error(`Unexpected path: ${path}`);
      });

      renderWithQuery(
        <HiringUnitsReportCard params="from=2026-11-01&to=2026-11-11" scopeKey="u1:true" />,
      );

      expect(vi.mocked(api)).not.toHaveBeenCalled();

      fireEvent.click(screen.getByRole("button", { name: t("reports.hiringUnitsOpen") }));
      expect(await screen.findByText("Khách hàng Alpha")).toBeInTheDocument();
      expect(screen.getByText(t("reports.hiringUnitsKindClient"))).toBeInTheDocument();
      expect(screen.getByText(t("reports.hiringUnitsKindDepartment"))).toBeInTheDocument();
      expect(screen.getByText(t("reports.hiringUnitsInactive"))).toBeInTheDocument();
      expect(screen.getByText("2 / 3")).toBeInTheDocument();
      expect(screen.getByText("50%")).toBeInTheDocument();

      fireEvent.click(screen.getByRole("button", { name: t("ranking.export") }));
      await waitFor(() => {
        expect(vi.mocked(api)).toHaveBeenCalledWith(
          "/reports/hiring-units/export.xlsx?from=2026-11-01&to=2026-11-11",
          { responseType: "blob" },
        );
      });
    } finally {
      Object.defineProperty(URL, "createObjectURL", { value: origCreate, configurable: true });
      Object.defineProperty(URL, "revokeObjectURL", { value: origRevoke, configurable: true });
    }
  });

  it("maps every backend audit action from T04–T57 to non-empty Vietnamese labels", () => {
    const expectedActions = [
      "candidate.purge",
      "candidate.consent",
      "candidate.retention_extend",
      "data_request.create",
      "candidate.export",
      "view",
      "download",
      "cv_review.view",
      "cv_review.approved",
      "user.role_change",
      "user.updated",
      "user.password_reset",
      "auth.password_changed",
      "auth.password_reset_requested",
      "auth.password_reset_completed",
      "job.cloned",
      "interview.cancelled",
      "interview.scorecard_saved",
      "interview.calendar_synced",
      "interview.calendar_retry",
      "email.bulk_confirmed",
      "operations.connection_test",
      "report.draft_created",
      "report.draft_edited",
      "report.draft_regenerated",
      "report.approved",
      "report.delivery_retried",
      "report.generation_completed",
      "report.telegram_claimed",
      "report.telegram_receipt",
      "integration.access",
      "integration.cv_uploaded",
      "integration.endpoint_updated",
      "integration.test_requested",
      "integration.token_issued",
      "integration.token_revoked",
      "job.publish_requested",
      "job.unpublish_requested",
      "job.publication_synced",
      "zalo.template_created",
      "zalo.template_updated",
      "zalo.message_drafted",
      "zalo.message_confirmed",
      "zalo.message_sent",
      "zalo.message_cancelled",
    ];
    for (const action of expectedActions) {
      const key = auditActionLabels[action];
      expect(key, `Missing Vietnamese label for audit action: ${action}`).toBeDefined();
      expect(t(key).trim().length).toBeGreaterThan(0);
    }
  });
});
