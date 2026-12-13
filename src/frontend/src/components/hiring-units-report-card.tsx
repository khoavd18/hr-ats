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

type HiringUnitItem = {
  hiring_unit_id: string;
  hiring_unit_name: string;
  kind: "client" | "department";
  is_active: boolean;
  open_jobs: number;
  total_jobs: number;
  new_cvs: number;
  submitted: number;
  interviews: number;
  offers: number;
  placements: number;
  interview_to_offer_rate: number | null;
  placement_revenue: {
    amount: number | null;
    known_count: number;
    missing_count: number;
  };
};

type HiringUnitsReportResponse = {
  items: HiringUnitItem[];
};

const numberFmt = new Intl.NumberFormat("vi-VN");
const percentFmt = new Intl.NumberFormat("vi-VN", {
  style: "percent",
  maximumFractionDigits: 1,
});
const currencyFmt = new Intl.NumberFormat("vi-VN", {
  style: "currency",
  currency: "VND",
  maximumFractionDigits: 0,
});

export function HiringUnitsReportCard({ params, scopeKey }: { params: string; scopeKey: string }) {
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
    queryKey: ["reports-hiring-units", scopeKey, params],
    queryFn: ({ signal }) =>
      api<HiringUnitsReportResponse>(`/reports/hiring-units?${params}`, { signal }),
    enabled: open,
    retry: false,
  });

  async function downloadExcel() {
    if (exporting) return;
    setExporting(true);
    setExportError(false);
    try {
      const blob = await api<Blob>(`/reports/hiring-units/export.xlsx?${params}`, {
        responseType: "blob",
      });
      if (!mounted.current) return;
      const search = new URLSearchParams(params);
      const from = search.get("from") ?? "tu";
      const to = search.get("to") ?? "den";
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `don-vi-tuyen-${from}-${to}.xlsx`;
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
          <h2 className="text-lg font-semibold">{t("reports.hiringUnitsTitle")}</h2>
          <p className="text-sm text-muted-foreground">{t("reports.hiringUnitsHelp")}</p>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          aria-expanded={open}
          onClick={() => setOpen((prev) => !prev)}
        >
          {t(open ? "reports.hiringUnitsClose" : "reports.hiringUnitsOpen")}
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
                <Badge variant="secondary">
                  {t("reports.hiringUnitsCount").replace(
                    "{count}",
                    numberFmt.format(query.data.items.length),
                  )}
                </Badge>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={exporting || query.data.items.length === 0}
                  onClick={() => void downloadExcel()}
                >
                  {exporting ? t("ranking.exporting") : t("ranking.export")}
                </Button>
              </div>
              {exportError && (
                <p role="alert" className="text-sm text-destructive">
                  {t("ranking.exportError")}
                </p>
              )}
              {query.data.items.length === 0 ? (
                <p className="text-sm text-muted-foreground">{t("reports.hiringUnitsEmpty")}</p>
              ) : (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>{t("reports.hiringUnitsColUnit")}</TableHead>
                        <TableHead>{t("reports.hiringUnitsColKind")}</TableHead>
                        <TableHead className="text-right">
                          {t("reports.hiringUnitsColJobs")}
                        </TableHead>
                        <TableHead className="text-right">
                          {t("reports.hiringUnitsColNewCvs")}
                        </TableHead>
                        <TableHead className="text-right">
                          {t("reports.hiringUnitsColSubmitted")}
                        </TableHead>
                        <TableHead className="text-right">
                          {t("reports.hiringUnitsColInterviews")}
                        </TableHead>
                        <TableHead className="text-right">
                          {t("reports.hiringUnitsColOffers")}
                        </TableHead>
                        <TableHead className="text-right">
                          {t("reports.hiringUnitsColPlacements")}
                        </TableHead>
                        <TableHead className="text-right">
                          {t("reports.hiringUnitsColOfferRate")}
                        </TableHead>
                        <TableHead className="text-right">
                          {t("reports.hiringUnitsColRevenue")}
                        </TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {query.data.items.map((item) => (
                        <TableRow key={item.hiring_unit_id}>
                          <TableCell className="font-medium">
                            <div className="flex flex-wrap items-center gap-2">
                              <span>{item.hiring_unit_name}</span>
                              {!item.is_active && (
                                <Badge variant="outline">{t("reports.hiringUnitsInactive")}</Badge>
                              )}
                            </div>
                          </TableCell>
                          <TableCell>
                            <Badge variant="secondary">
                              {t(
                                item.kind === "client"
                                  ? "reports.hiringUnitsKindClient"
                                  : "reports.hiringUnitsKindDepartment",
                              )}
                            </Badge>
                          </TableCell>
                          <TableCell className="text-right">
                            {`${numberFmt.format(item.open_jobs)} / ${numberFmt.format(item.total_jobs)}`}
                          </TableCell>
                          <TableCell className="text-right">
                            {numberFmt.format(item.new_cvs)}
                          </TableCell>
                          <TableCell className="text-right">
                            {numberFmt.format(item.submitted)}
                          </TableCell>
                          <TableCell className="text-right">
                            {numberFmt.format(item.interviews)}
                          </TableCell>
                          <TableCell className="text-right">
                            {numberFmt.format(item.offers)}
                          </TableCell>
                          <TableCell className="text-right font-semibold">
                            {numberFmt.format(item.placements)}
                          </TableCell>
                          <TableCell className="text-right">
                            {item.interview_to_offer_rate !== null
                              ? percentFmt.format(item.interview_to_offer_rate)
                              : t("ops.na")}
                          </TableCell>
                          <TableCell className="text-right">
                            {item.placement_revenue.amount !== null
                              ? currencyFmt.format(item.placement_revenue.amount)
                              : t("ops.na")}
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
