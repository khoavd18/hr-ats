"use client";

import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { t } from "@/i18n/vi";
import { api, ApiError } from "@/lib/api";

type InboundChannel =
  "topcv" | "vietnamworks" | "linkedin" | "itviec" | "careerviet" | "glints" | "direct_email";

type SourcesResponse = {
  total_processed: number;
  total_ignored: number;
  items: { channel: InboundChannel; processed: number; ignored: number; share: number | null }[];
};

const numberFmt = new Intl.NumberFormat("vi-VN");
const percentFmt = new Intl.NumberFormat("vi-VN", {
  style: "percent",
  maximumFractionDigits: 1,
});

export function InboundSourcesCard({
  fromDate,
  toDate,
  scopeKey,
}: {
  fromDate: string;
  toDate: string;
  scopeKey: string;
}) {
  const [open, setOpen] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState(false);
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  const query = useQuery({
    queryKey: ["reports-sources", scopeKey, fromDate, toDate],
    queryFn: ({ signal }) =>
      api<SourcesResponse>(
        `/reports/sources?from=${encodeURIComponent(fromDate)}&to=${encodeURIComponent(toDate)}`,
        { signal },
      ),
    enabled: open,
    retry: false,
  });

  async function downloadExcel() {
    if (exporting) return;
    setExporting(true);
    setExportError(false);
    try {
      const blob = await api<Blob>(
        `/reports/sources/export.xlsx?from=${encodeURIComponent(fromDate)}&to=${encodeURIComponent(toDate)}`,
        { responseType: "blob" },
      );
      if (!mounted.current) return;
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `nguon-email-cv-${fromDate}-${toDate}.xlsx`;
      anchor.style.display = "none";
      document.body.append(anchor);
      anchor.click();
      anchor.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch {
      if (mounted.current) setExportError(true);
    } finally {
      if (mounted.current) setExporting(false);
    }
  }

  return (
    <section className="space-y-4 rounded-lg border bg-card p-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <h2 className="text-lg font-semibold">{t("reports.sourcesTitle")}</h2>
          <p className="text-sm text-muted-foreground">{t("reports.sourcesHelp")}</p>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          aria-expanded={open}
          onClick={() => setOpen((prev) => !prev)}
        >
          {t(open ? "reports.sourcesClose" : "reports.sourcesOpen")}
        </Button>
      </div>
      {open && (
        <div className="space-y-3">
          {query.isPending && <p role="status">{t("common.loading")}</p>}
          {query.isError && (
            <div className="space-y-2">
              <p role="alert" className="text-sm text-destructive">
                {query.error instanceof ApiError ? query.error.message : t("api.unknown")}
              </p>
              <Button size="sm" variant="outline" onClick={() => void query.refetch()}>
                {t("common.retry")}
              </Button>
            </div>
          )}
          {query.data && (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap gap-2">
                  <Badge variant="secondary">
                    {`${t("reports.sourcesProcessed")}: ${numberFmt.format(query.data.total_processed)}`}
                  </Badge>
                  {query.data.total_ignored > 0 && (
                    <Badge variant="outline">
                      {`${t("reports.sourcesIgnored")}: ${numberFmt.format(query.data.total_ignored)}`}
                    </Badge>
                  )}
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={exporting}
                  onClick={() => void downloadExcel()}
                >
                  {exporting ? t("ranking.exporting") : t("reports.sourcesExport")}
                </Button>
              </div>
              {exportError && (
                <p role="alert" className="text-sm text-destructive">
                  {t("reports.exportError")}
                </p>
              )}
              {query.data.total_processed === 0 && query.data.total_ignored === 0 ? (
                <p className="text-sm text-muted-foreground">{t("reports.sourcesEmpty")}</p>
              ) : (
                <div className="rounded-lg border">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>{t("reports.sourcesChannel")}</TableHead>
                        <TableHead>{t("reports.sourcesProcessedCol")}</TableHead>
                        <TableHead>{t("reports.sourcesIgnoredCol")}</TableHead>
                        <TableHead>{t("reports.sourcesShare")}</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {query.data.items.map((row) => (
                        <TableRow key={row.channel}>
                          <TableCell>{t(`reports.source.${row.channel}`)}</TableCell>
                          <TableCell>{numberFmt.format(row.processed)}</TableCell>
                          <TableCell>{numberFmt.format(row.ignored)}</TableCell>
                          <TableCell>
                            {row.share === null
                              ? t("reports.undefined")
                              : percentFmt.format(row.share)}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </section>
  );
}
