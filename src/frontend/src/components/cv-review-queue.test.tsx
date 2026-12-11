import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { CvReviewQueue } from "@/components/cv-review-queue";
import { api } from "@/lib/api";
import type { IdentityCheck, ReviewDetail } from "@/lib/cv-review-types";
import { t } from "@/i18n/vi";

vi.mock("@/lib/api", async (original) => ({
  ...(await original<typeof import("@/lib/api")>()),
  api: vi.fn(),
}));

let detail: ReviewDetail;
let checked: IdentityCheck;
beforeEach(() => {
  vi.mocked(api).mockReset();
  detail = {
    id: "synthetic-file",
    original_filename: "cv-gia.docx",
    mime_type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    size_bytes: 100,
    created_at: "2026-12-06T02:00:00Z",
    job_id: null,
    job_title: null,
    source: "email",
    reason: "identity",
    status: "failed",
    review_revision: 0,
    extracted_text: "Họ tên: Nhân vật giả <script>khong-chay()</script>\nKỹ năng: Python, SQL",
    review_text: null,
    identity_blocked: false,
    identity_match: {
      id: "synthetic-person",
      full_name: "Nhân vật có sẵn giả",
      email: "review-person@example.invalid",
      phone: null,
    },
  };
  checked = { identity_match: null, identity_blocked: false };
  vi.mocked(api).mockImplementation(async (path) => {
    if (path.startsWith("/cv-review?"))
      return { items: [structuredClone(detail)], total: 1, page: 1, page_size: 20 };
    if (path === "/cv-review/synthetic-file") return structuredClone(detail);
    if (path.endsWith("/identity-check")) return checked;
    if (path.endsWith("/retry")) return { id: detail.id, status: "pending", review_revision: 1 };
    throw new Error("Unexpected synthetic request");
  });
});

function show() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <CvReviewQueue />
    </QueryClientProvider>,
  );
}

async function open() {
  show();
  await userEvent.click(await screen.findByRole("button", { name: t("review.open") }));
  return within(await screen.findByRole("dialog"));
}

it("requires explicit identity confirmation before submitting and renders CV text safely", async () => {
  const dialog = await open();
  const submit = await dialog.findByRole("button", { name: t("review.submit") });
  expect(submit).toBeDisabled();
  expect(document.querySelector("script")).toBeNull();
  await userEvent.click(dialog.getByRole("checkbox", { name: t("review.confirmIdentity") }));
  await userEvent.click(submit);
  await waitFor(() =>
    expect(api).toHaveBeenCalledWith("/cv-review/synthetic-file/retry", {
      method: "POST",
      body: JSON.stringify({
        expected_revision: 0,
        text: null,
        candidate_id: "synthetic-person",
        confirm_identity: true,
      }),
    }),
  );
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
});

it("rechecks contacts after an edit and clears the previous confirmation", async () => {
  const user = userEvent.setup();
  const dialog = await open();
  await user.click(await dialog.findByRole("checkbox", { name: t("review.confirmIdentity") }));
  await user.click(dialog.getByText(t("review.editText")));
  const input = dialog.getByLabelText(t("review.text"));
  await user.clear(input);
  await user.type(input, "Họ tên: Nhân vật hiệu chỉnh giả\nKỹ năng: SQL, Python");
  expect(dialog.getByRole("button", { name: t("review.submit") })).toBeDisabled();
  expect(dialog.queryByRole("checkbox")).not.toBeInTheDocument();
  await user.click(dialog.getByRole("button", { name: t("review.check") }));
  const submit = dialog.getByRole("button", { name: t("review.submit") });
  await waitFor(() => expect(submit).toBeEnabled());
  await user.click(submit);
  await waitFor(() =>
    expect(api).toHaveBeenCalledWith("/cv-review/synthetic-file/retry", {
      method: "POST",
      body: JSON.stringify({
        expected_revision: 0,
        text: "Họ tên: Nhân vật hiệu chỉnh giả\nKỹ năng: SQL, Python",
        candidate_id: null,
        confirm_identity: false,
      }),
    }),
  );
});

it("does not allow submission when identity cannot be reviewed with current permissions", async () => {
  detail.identity_match = null;
  detail.identity_blocked = true;
  const dialog = await open();
  expect(await dialog.findByText(t("review.blocked"))).toBeInTheDocument();
  expect(dialog.getByRole("button", { name: t("review.submit") })).toBeDisabled();
});

it("filters the queue and explains an empty result", async () => {
  vi.mocked(api).mockResolvedValue({ items: [], total: 0, page: 1, page_size: 20 });
  show();
  expect(await screen.findByText(t("review.empty"))).toBeInTheDocument();
  await userEvent.selectOptions(screen.getByLabelText(t("review.filter")), "privacy");
  await waitFor(() =>
    expect(api).toHaveBeenCalledWith(
      "/cv-review?page=1&page_size=20&reason=privacy",
      expect.objectContaining({ signal: expect.anything() }),
    ),
  );
});
