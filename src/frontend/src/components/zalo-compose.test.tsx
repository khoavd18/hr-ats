import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { ZaloCompose } from "@/components/zalo-compose";
import { t } from "@/i18n/vi";
import { api } from "@/lib/api";

vi.mock("@/lib/api", async (original) => ({
  ...(await original<typeof import("@/lib/api")>()),
  api: vi.fn(),
}));

function renderCompose(hasConsent = true) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <ZaloCompose applicationId="app-1" phone="0900000001" hasConsent={hasConsent} />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.mocked(api).mockReset();
});

it("stays lazy until opened and blocks drafting when candidate has no consent", async () => {
  const user = userEvent.setup();
  vi.mocked(api).mockImplementation(async (path) => {
    if (path === "/zalo/templates") return { items: [] };
    if (path === "/applications/app-1/zalo-messages") return { enabled: false, items: [] };
    throw new Error(`Unexpected: ${path}`);
  });
  renderCompose(false);
  expect(api).not.toHaveBeenCalled();

  await user.click(screen.getByRole("button", { name: t("zalo.open") }));
  await waitFor(() => expect(screen.getByText(t("zalo.noConsent"))).toBeVisible());
  expect(screen.getByText(t("zalo.disabledNotice"))).toBeVisible();
});

it("creates draft, shows preview, and demands ConfirmDialog before POST /send", async () => {
  const user = userEvent.setup();
  let messages: unknown[] = [];
  vi.mocked(api).mockImplementation(async (path, init) => {
    if (path === "/zalo/templates") {
      return {
        items: [
          {
            id: "tpl-uuid-1",
            template_id: "300001",
            name: "Mời phỏng vấn giả",
            purpose: "interview_invite",
            param_keys: ["candidate_name"],
            is_active: true,
          },
        ],
      };
    }
    if (path === "/applications/app-1/zalo-messages" && !init?.method) {
      return { enabled: true, items: messages };
    }
    if (path === "/applications/app-1/zalo-messages" && init?.method === "POST") {
      const created = {
        id: "msg-1",
        application_id: "app-1",
        template_id: "tpl-uuid-1",
        template_code: "300001",
        template_name: "Mời phỏng vấn giả",
        to_phone: "84900000001",
        template_data: { candidate_name: "Ứng viên Giả" },
        status: "draft",
        external_message_id: null,
        error_code: null,
        confirmed_at: null,
        sent_at: null,
        created_at: "2026-12-11T00:00:00Z",
      };
      messages = [created];
      return created;
    }
    if (path === "/zalo/messages/msg-1/send" && init?.method === "POST") {
      messages = [{ ...(messages[0] as object), status: "queued" }];
      return messages[0];
    }
    throw new Error(`Unexpected: ${path}`);
  });

  renderCompose(true);
  await user.click(screen.getByRole("button", { name: t("zalo.open") }));
  await waitFor(() => expect(screen.getByLabelText("candidate_name")).toBeVisible());

  await user.type(screen.getByLabelText("candidate_name"), "Ứng viên Giả");
  await user.click(screen.getByRole("button", { name: t("zalo.saveDraft") }));
  await waitFor(() => expect(screen.getByText("Ứng viên Giả")).toBeVisible());
  // Never calls /send automatically when saving a draft.
  expect(api).not.toHaveBeenCalledWith("/zalo/messages/msg-1/send", { method: "POST" });

  await user.click(screen.getByRole("button", { name: t("zalo.sendTrigger") }));
  expect(screen.getByText(t("zalo.confirmTitle"))).toBeVisible();
  expect(api).not.toHaveBeenCalledWith("/zalo/messages/msg-1/send", { method: "POST" });

  await user.click(screen.getByRole("button", { name: t("zalo.send") }));
  await waitFor(() =>
    expect(api).toHaveBeenCalledWith("/zalo/messages/msg-1/send", { method: "POST" }),
  );
  expect(screen.getByText(t("zalo.queued"))).toBeVisible();
});

it("reflects updated candidate phone immediately without stale state", async () => {
  const user = userEvent.setup();
  vi.mocked(api).mockImplementation(async (path) => {
    if (path === "/zalo/templates") {
      return {
        items: [
          {
            id: "tpl-uuid-1",
            template_id: "300001",
            name: "Mời phỏng vấn giả",
            purpose: "interview_invite",
            param_keys: [],
            is_active: true,
          },
        ],
      };
    }
    if (path === "/applications/app-1/zalo-messages") return { enabled: true, items: [] };
    throw new Error(`Unexpected: ${path}`);
  });
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  const { rerender } = render(
    <QueryClientProvider client={client}>
      <ZaloCompose applicationId="app-1" phone="0900000001" hasConsent={true} />
    </QueryClientProvider>,
  );
  await user.click(screen.getByRole("button", { name: t("zalo.open") }));
  await waitFor(() => expect(screen.getByText("0900000001")).toBeVisible());
  rerender(
    <QueryClientProvider client={client}>
      <ZaloCompose applicationId="app-1" phone="0988888777" hasConsent={true} />
    </QueryClientProvider>,
  );
  expect(screen.getByText("0988888777")).toBeVisible();
  expect(screen.queryByText("0900000001")).toBeNull();
});
