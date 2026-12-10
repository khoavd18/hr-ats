import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { AccountSecurity } from "@/components/account-security";
import { t } from "@/i18n/vi";

const mocks = vi.hoisted(() => ({
  api: vi.fn(),
  reload: vi.fn(),
  user: {
    id: "00000000-0000-0000-0000-000000000001",
    email: "hr@example.invalid",
    full_name: "Nhân sự giả",
    role: "recruiter",
    is_active: true,
    last_login_at: null,
    created_at: "2026-12-10T01:00:00Z",
    updated_at: "2026-12-10T01:00:00Z",
  },
}));

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return { ...actual, api: mocks.api };
});
vi.mock("@/components/auth-provider", () => ({
  useAuth: () => ({ user: mocks.user, reload: mocks.reload }),
}));
vi.mock("sonner", () => ({
  toast: { success: vi.fn(), error: vi.fn() },
}));

function renderAccount() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <AccountSecurity />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  mocks.api.mockReset();
  mocks.reload.mockReset();
  mocks.api.mockImplementation((path: string) => {
    if (path === "/auth/sessions") {
      return Promise.resolve({
        items: [
          {
            id: "sess-1",
            device_label: "Chrome · Windows",
            ip_address: "127.0.0.1",
            created_at: "2026-12-10T01:00:00Z",
            last_seen_at: "2026-12-10T02:00:00Z",
            expires_at: "2026-12-17T02:00:00Z",
            is_current: true,
          },
          {
            id: "sess-2",
            device_label: "Safari · iOS",
            ip_address: "10.0.0.5",
            created_at: "2026-12-09T01:00:00Z",
            last_seen_at: "2026-12-09T08:00:00Z",
            expires_at: "2026-12-16T08:00:00Z",
            is_current: false,
          },
        ],
      });
    }
    return Promise.resolve(undefined);
  });
});

it("lists active sessions and allows revoking another device", async () => {
  renderAccount();
  expect(await screen.findByText("Chrome · Windows")).toBeVisible();
  expect(screen.getByText(t("account.currentDevice"))).toBeVisible();
  expect(screen.getByText("Safari · iOS")).toBeVisible();

  fireEvent.click(screen.getByRole("button", { name: t("account.revokeSession") }));
  await waitFor(() =>
    expect(mocks.api).toHaveBeenCalledWith("/auth/sessions/sess-2", { method: "DELETE" }),
  );
});

it("validates password confirmation mismatch before calling API", async () => {
  renderAccount();
  await screen.findByText("Chrome · Windows");

  fireEvent.change(screen.getByLabelText(t("account.currentPassword")), {
    target: { value: "old-synthetic-password" },
  });
  fireEvent.change(screen.getByLabelText(t("auth.newPassword")), {
    target: { value: "new-synthetic-password-1" },
  });
  fireEvent.change(screen.getByLabelText(t("auth.confirmPassword")), {
    target: { value: "new-synthetic-password-2" },
  });
  fireEvent.click(screen.getByRole("button", { name: t("account.changePasswordSubmit") }));

  expect(await screen.findByRole("alert")).toHaveTextContent(t("auth.passwordMismatch"));
  expect(mocks.api).not.toHaveBeenCalledWith("/auth/change-password", expect.anything());
});

it("submits password change and reloads auth state", async () => {
  renderAccount();
  await screen.findByText("Chrome · Windows");

  fireEvent.change(screen.getByLabelText(t("account.currentPassword")), {
    target: { value: "old-synthetic-password" },
  });
  fireEvent.change(screen.getByLabelText(t("auth.newPassword")), {
    target: { value: "new-synthetic-password-1" },
  });
  fireEvent.change(screen.getByLabelText(t("auth.confirmPassword")), {
    target: { value: "new-synthetic-password-1" },
  });
  fireEvent.click(screen.getByRole("button", { name: t("account.changePasswordSubmit") }));

  await waitFor(() =>
    expect(mocks.api).toHaveBeenCalledWith("/auth/change-password", {
      method: "POST",
      body: JSON.stringify({
        current_password: "old-synthetic-password",
        new_password: "new-synthetic-password-1",
      }),
    }),
  );
  await waitFor(() => expect(mocks.reload).toHaveBeenCalled());
});
