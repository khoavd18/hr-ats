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

type RejectionCode =
  | "missing_skills"
  | "missing_experience"
  | "salary_mismatch"
  | "no_response"
  | "hiring_unit_declined"
  | "other";

type RejectionsResponse = {
  total: number;
  unclassified: number;
  items: { code: RejectionCode; count: number; share: number | null }[];
};

const numberFmt = new Intl.NumberFormat("vi-VN");
const percentFmt = new Intl.NumberFormat("vi-VN", {
  style: "percent",
  maximumFractionDigits: 1,
});

export function RejectionReasonsCard({ params, scopeKey }: { params: string; scopeKey: string }) {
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
    queryKey: ["reports-rejections", scopeKey, params],
    queryFn: ({ signal }) => api<RejectionsResponse>(`/reports/rejections?${params}`, { signal }),
    enabled: open,
    retry: false,
  });

  async function downloadExcel() {
    if (exporting) return;
    setExporting(true);
    setExportError(false);
    try {
      const blob = await api<Blob>(`/reports/rejections/export.xlsx?${params}`, {
        responseType: "blob",
      });
      if (!mounted.current) return;
      const search = new URLSearchParams(params);
      const from = search.get("from") ?? "tu";
      const to = search.get("to") ?? "den";
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `ly-do-tu-choi-${from}-${to}.xlsx`;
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
          <h2 className="text-lg font-semibold">{t("reports.rejectionsTitle")}</h2>
          <p className="text-sm text-muted-foreground">{t("reports.rejectionsHelp")}</p>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          aria-expanded={open}
          onClick={() => setOpen((prev) => !prev)}
        >
          {t(open ? "reports.rejectionsClose" : "reports.rejectionsOpen")}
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
                    {`${t("reports.rejectionsTotal")}: ${numberFmt.format(query.data.total)}`}
                  </Badge>
                  {query.data.unclassified > 0 && (
                    <Badge variant="outline">
                      {`${t("reports.rejectionsUnclassified")}: ${numberFmt.format(query.data.unclassified)}`}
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
                  {exporting ? t("ranking.exporting") : t("reports.rejectionsExport")}
                </Button>
              </div>
              {exportError && (
                <p role="alert" className="text-sm text-destructive">
                  {t("reports.exportError")}
                </p>
              )}
              {query.data.total === 0 ? (
                <p className="text-sm text-muted-foreground">{t("reports.rejectionsEmpty")}</p>
              ) : (
                <div className="rounded-lg border">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>{t("reports.rejectionsReason")}</TableHead>
                        <TableHead>{t("reports.count")}</TableHead>
                        <TableHead>{t("reports.rejectionsShare")}</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {query.data.items.map((row) => (
                        <TableRow key={row.code}>
                          <TableCell>{t(`reports.rejection.${row.code}`)}</TableCell>
                          <TableCell>{numberFmt.format(row.count)}</TableCell>
                          <TableCell>
                            {row.share === null
                              ? t("reports.undefined")
                              : percentFmt.format(row.share)}
                          </TableCell>
                        </TableRow>
                      ))}
                      {query.data.unclassified > 0 && (
                        <TableRow key="unclassified">
                          <TableCell>{t("reports.rejectionsUnclassified")}</TableCell>
                          <TableCell>{numberFmt.format(query.data.unclassified)}</TableCell>
                          <TableCell>
                            {query.data.total === 0
                              ? t("reports.undefined")
                              : percentFmt.format(query.data.unclassified / query.data.total)}
                          </TableCell>
                        </TableRow>
                      )}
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
