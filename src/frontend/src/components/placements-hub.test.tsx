import type { ReactElement } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { PlacementsHub } from "@/components/placements-hub";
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

const sampleResponse = {
  items: [
    {
      id: "pl-1",
      application_id: "app-1",
      candidate_name: "Nguyễn Văn Giả",
      job_id: "job-1",
      job_title: "Kỹ sư Backend",
      hiring_unit_id: "unit-1",
      hiring_unit_name: "Khách hàng Sao Mai",
      owner_id: "u-1",
      owner_name: "HR Lan",
      start_date: "2026-11-01",
      guarantee_until: "2026-12-18",
      fee_amount: 30000000,
      status: "active" as const,
      offer_salary: 45000000,
      guarantee_days_left: 5,
      guarantee_alert: "expiring" as const,
      updated_at: "2026-12-10T00:00:00Z",
    },
    {
      id: "pl-2",
      application_id: "app-2",
      candidate_name: "Trần Thị Giả",
      job_id: "job-2",
      job_title: "Chuyên viên QA",
      hiring_unit_id: "unit-2",
      hiring_unit_name: "Khối Sản phẩm",
      owner_id: "u-2",
      owner_name: "HR Minh",
      start_date: "2026-09-01",
      guarantee_until: "2026-12-10",
      fee_amount: null,
      status: "active" as const,
      offer_salary: null,
      guarantee_days_left: -3,
      guarantee_alert: "expired" as const,
      updated_at: "2026-12-10T00:00:00Z",
    },
  ],
  total: 2,
  summary: {
    total_count: 2,
    active_count: 2,
    completed_count: 0,
    left_in_guarantee_count: 0,
    expiring_soon_count: 1,
    total_fee_amount: 30000000,
    known_fee_count: 1,
    missing_fee_count: 1,
  },
};

describe("PlacementsHub", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders summary KPIs, guarantee alerts, filters expiring rows, completes via confirm, and exports Excel", async () => {
    const origCreate = URL.createObjectURL;
    const origRevoke = URL.revokeObjectURL;
    const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    Object.defineProperty(URL, "createObjectURL", {
      value: vi.fn(() => "blob:placements-xlsx"),
      configurable: true,
    });
    Object.defineProperty(URL, "revokeObjectURL", { value: vi.fn(), configurable: true });

    try {
      vi.mocked(api).mockImplementation(async (path: string, init?: RequestInit) => {
        if (path.startsWith("/jobs?")) {
          return { items: [{ id: "job-1", title: "Kỹ sư Backend" }], total: 1 };
        }
        if (path.startsWith("/placements/export.xlsx?")) {
          return new Blob(["xlsx"], {
            type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
          });
        }
        if (path.startsWith("/placements?")) {
          return sampleResponse;
        }
        if (path === "/placements/pl-1" && init?.method === "PATCH") {
          return { ...sampleResponse.items[0], status: "completed" };
        }
        throw new Error(`Unexpected request: ${path}`);
      });

      renderWithQuery(<PlacementsHub />);

      expect(await screen.findByText("Nguyễn Văn Giả")).toBeInTheDocument();
      expect(screen.getByText("Khách hàng Sao Mai")).toBeInTheDocument();
      expect(
        screen.getByText(t("placements.alertExpiringDays").replace("{days}", "5")),
      ).toBeInTheDocument();
      expect(
        screen.getByText(t("placements.alertExpiredDays").replace("{days}", "3")),
      ).toBeInTheDocument();

      // Quick filter via expiring warning banner.
      fireEvent.click(screen.getByRole("button", { name: t("placements.expiringAction") }));
      await waitFor(() => {
        expect(vi.mocked(api)).toHaveBeenCalledWith(
          expect.stringContaining("guarantee_state=expiring"),
          expect.anything(),
        );
      });

      // Mark placement completed with mandatory confirmation dialog.
      const completeButtons = await screen.findAllByRole("button", {
        name: t("placements.markCompleted"),
      });
      fireEvent.click(completeButtons[0]);
      expect(await screen.findByText(t("placements.completeTitle"))).toBeInTheDocument();
      const dialogConfirmButtons = screen.getAllByRole("button", {
        name: t("placements.markCompleted"),
      });
      fireEvent.click(dialogConfirmButtons[dialogConfirmButtons.length - 1]);
      await waitFor(() => {
        expect(vi.mocked(api)).toHaveBeenCalledWith(
          "/placements/pl-1",
          expect.objectContaining({
            method: "PATCH",
            body: JSON.stringify({ status: "completed" }),
          }),
        );
      });

      // Export Excel uses current filter state.
      fireEvent.click(screen.getByRole("button", { name: t("ranking.export") }));
      await waitFor(() => {
        expect(vi.mocked(api)).toHaveBeenCalledWith(
          expect.stringContaining("/placements/export.xlsx?"),
          { responseType: "blob" },
        );
      });

      // Open candidate profile drawer.
      fireEvent.click(screen.getByRole("button", { name: "Nguyễn Văn Giả" }));
      expect(await screen.findByTestId("mock-profile")).toHaveTextContent("app-1");
    } finally {
      clickSpy.mockRestore();
      Object.defineProperty(URL, "createObjectURL", { value: origCreate, configurable: true });
      Object.defineProperty(URL, "revokeObjectURL", { value: origRevoke, configurable: true });
    }
  });
});
