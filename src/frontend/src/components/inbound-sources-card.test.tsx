import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { InboundSourcesCard } from "@/components/inbound-sources-card";
import { t } from "@/i18n/vi";

const apiMock = vi.fn();

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    api: (...args: unknown[]) => apiMock(...args),
  };
});

describe("InboundSourcesCard", () => {
  it("loads mailbox channel breakdown only after expanding and renders rows", async () => {
    apiMock.mockResolvedValueOnce({
      total_processed: 4,
      total_ignored: 1,
      items: [
        { channel: "topcv", processed: 3, ignored: 0, share: 0.75 },
        { channel: "vietnamworks", processed: 1, ignored: 0, share: 0.25 },
        { channel: "linkedin", processed: 0, ignored: 0, share: 0 },
        { channel: "itviec", processed: 0, ignored: 0, share: 0 },
        { channel: "careerviet", processed: 0, ignored: 0, share: 0 },
        { channel: "glints", processed: 0, ignored: 0, share: 0 },
        { channel: "direct_email", processed: 0, ignored: 1, share: 0 },
      ],
    });
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={client}>
        <InboundSourcesCard fromDate="2026-12-01" toDate="2026-12-11" scopeKey="u1:admin" />
      </QueryClientProvider>,
    );

    expect(apiMock).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: t("reports.sourcesOpen") }));

    expect(await screen.findByText(t("reports.source.topcv"))).toBeInTheDocument();
    expect(apiMock).toHaveBeenCalledWith(
      "/reports/sources?from=2026-12-01&to=2026-12-11",
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    );
    expect(screen.getByText(`${t("reports.sourcesProcessed")}: 4`)).toBeInTheDocument();
    expect(screen.getByText(`${t("reports.sourcesIgnored")}: 1`)).toBeInTheDocument();
    expect(screen.getByText(t("reports.source.direct_email"))).toBeInTheDocument();
  });
});
