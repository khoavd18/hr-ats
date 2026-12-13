import type { ReactElement } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { BulkEmailDialog } from "@/components/bulk-email-dialog";
import { t } from "@/i18n/vi";
import { api } from "@/lib/api";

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

const previewPayload = {
  template_id: "tpl-1",
  template_name: "Thư cảm ơn ứng viên",
  template_subject: "Cảm ơn {{candidate_name}}",
  template_body: "Xin chào {{candidate_name}}",
  ready: [
    {
      application_id: "app-1",
      candidate_name: "Nguyễn An Giả",
      to_email: "an@example.invalid",
      subject: "Cảm ơn Nguyễn An Giả",
      body: "Xin chào Nguyễn An Giả",
      body_html: "<p>Xin chào Nguyễn An Giả</p>",
      has_calendar: false,
    },
    {
      application_id: "app-2",
      candidate_name: "Trần Bình Giả",
      to_email: "binh@example.invalid",
      subject: "Cảm ơn Trần Bình Giả",
      body: "Xin chào Trần Bình Giả",
      body_html: "<p>Xin chào Trần Bình Giả</p>",
      has_calendar: true,
    },
  ],
  skipped: [
    {
      application_id: "app-3",
      candidate_name: "Lê Không Email",
      code: "EMAIL_NO_ADDRESS",
      message: "Chưa có địa chỉ email người nhận.",
    },
  ],
};

describe("BulkEmailDialog", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("enforces preview before send, invalidates preview on edit, and requires explicit confirmation", async () => {
    const onOpenChange = vi.fn();
    const onSent = vi.fn();

    vi.mocked(api).mockImplementation(async (path: string) => {
      if (path.startsWith("/email-messages/templates?")) {
        return { items: [{ id: "tpl-1", name: "Thư cảm ơn ứng viên" }] };
      }
      if (path === "/jobs/job-1/emails/bulk-preview") {
        return previewPayload;
      }
      if (path === "/jobs/job-1/emails/bulk-send") {
        return {
          queued: [
            {
              application_id: "app-1",
              candidate_name: "Nguyễn An Giả",
              message_id: "msg-1",
              to_email: "an@example.invalid",
              status: "queued",
            },
            {
              application_id: "app-2",
              candidate_name: "Trần Bình Giả",
              message_id: "msg-2",
              to_email: "binh@example.invalid",
              status: "queued",
            },
          ],
          failed: [],
        };
      }
      throw new Error(`Unexpected path: ${path}`);
    });

    renderWithQuery(
      <BulkEmailDialog
        jobId="job-1"
        selectedIds={["app-1", "app-2", "app-3"]}
        open={true}
        onOpenChange={onOpenChange}
        onSent={onSent}
      />,
    );

    const select = await screen.findByLabelText(t("bulkEmail.templateLabel"));
    fireEvent.change(select, { target: { value: "tpl-1" } });

    const sendBtnInitial = screen.getByRole("button", {
      name: t("bulkEmail.sendButton").replace("{count}", "0"),
    });
    expect(sendBtnInitial).toBeDisabled();

    // Preview per recipient.
    fireEvent.click(screen.getByRole("button", { name: t("bulkEmail.previewButton") }));
    expect(
      await screen.findByText(
        t("bulkEmail.summary").replace("{ready}", "2").replace("{skipped}", "1"),
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("Lê Không Email")).toBeInTheDocument();
    expect(screen.getByText("an@example.invalid")).toBeInTheDocument();

    // Switch preview to second recipient (has calendar badge).
    fireEvent.click(screen.getByRole("button", { name: "Trần Bình Giả" }));
    expect(screen.getByText("binh@example.invalid")).toBeInTheDocument();
    expect(screen.getByText(t("bulkEmail.calendarAttached"))).toBeInTheDocument();

    // Editing subject invalidates preview so send button is disabled until re-previewed.
    fireEvent.change(screen.getByLabelText(t("bulkEmail.subjectLabel")), {
      target: { value: "Tiêu đề mới {{candidate_name}}" },
    });
    expect(
      screen.getByRole("button", {
        name: t("bulkEmail.sendButton").replace("{count}", "0"),
      }),
    ).toBeDisabled();

    // Re-preview and open explicit ConfirmDialog.
    fireEvent.click(screen.getByRole("button", { name: t("bulkEmail.previewButton") }));
    const sendBtn = await screen.findByRole("button", {
      name: t("bulkEmail.sendButton").replace("{count}", "2"),
    });
    expect(sendBtn).toBeEnabled();
    fireEvent.click(sendBtn);

    expect(await screen.findByText(t("bulkEmail.confirmTitle"))).toBeInTheDocument();
    expect(
      vi.mocked(api).mock.calls.filter(([path]) => path === "/jobs/job-1/emails/bulk-send"),
    ).toHaveLength(0);

    fireEvent.click(screen.getByRole("button", { name: t("bulkEmail.confirmAction") }));
    await waitFor(() => {
      expect(vi.mocked(api)).toHaveBeenCalledWith(
        "/jobs/job-1/emails/bulk-send",
        expect.objectContaining({
          method: "POST",
          body: JSON.stringify({
            application_ids: ["app-1", "app-2"],
            template_id: "tpl-1",
            subject: "Cảm ơn {{candidate_name}}",
            body: "Xin chào {{candidate_name}}",
            confirmed: true,
          }),
        }),
      );
      expect(onSent).toHaveBeenCalledWith({ queued: 2, failed: 0 });
    });
  });
});
