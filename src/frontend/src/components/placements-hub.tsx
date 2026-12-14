"use client";

import { useEffect, useId, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { CandidateProfile } from "@/components/candidate-profile";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { QueryFeedback } from "@/components/query-feedback";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Sheet, SheetContent, SheetDescription, SheetTitle } from "@/components/ui/sheet";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { t, type TranslationKey } from "@/i18n/vi";
import { api, ApiError } from "@/lib/api";
import type { Job } from "@/lib/job-types";
import type { PlacementListItem, PlacementListResponse } from "@/lib/recruitment-types";

type StatusFilter = "" | "active" | "completed" | "left_in_guarantee";
type GuaranteeFilter = "" | "expiring" | "expired" | "in_guarantee";

const PAGE_SIZE = 20;

const numberFmt = new Intl.NumberFormat("vi-VN");
const currencyFmt = new Intl.NumberFormat("vi-VN", {
  style: "currency",
  currency: "VND",
  maximumFractionDigits: 0,
});

function vietnamDateString(): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Ho_Chi_Minh",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(new Date());
  const year = parts.find((p) => p.type === "year")?.value ?? "2026";
  const month = parts.find((p) => p.type === "month")?.value ?? "01";
  const day = parts.find((p) => p.type === "day")?.value ?? "01";
  return `${year}-${month}-${day}`;
}

function addDaysToIsoDate(isoDate: string, days: number): string {
  const base = new Date(`${isoDate}T00:00:00+07:00`);
  if (Number.isNaN(base.getTime())) return isoDate;
  const shifted = new Date(base.getTime() + days * 86_400_000);
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Ho_Chi_Minh",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(shifted);
  const year = parts.find((p) => p.type === "year")?.value ?? "2026";
  const month = parts.find((p) => p.type === "month")?.value ?? "01";
  const day = parts.find((p) => p.type === "day")?.value ?? "01";
  return `${year}-${month}-${day}`;
}

function formatViDate(isoDate: string | null): string {
  if (!isoDate) return t("ops.na");
  const dt = new Date(`${isoDate}T00:00:00+07:00`);
  if (Number.isNaN(dt.getTime())) return isoDate;
  return new Intl.DateTimeFormat("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    timeZone: "Asia/Ho_Chi_Minh",
  }).format(dt);
}

const statusLabelKeys: Record<PlacementListItem["status"], TranslationKey> = {
  active: "recruitment.placement.active",
  completed: "recruitment.placement.completed",
  left_in_guarantee: "recruitment.placement.left_in_guarantee",
};

const statusBadgeVariant: Record<
  PlacementListItem["status"],
  "default" | "secondary" | "destructive" | "outline"
> = {
  active: "secondary",
  completed: "default",
  left_in_guarantee: "destructive",
};

export function PlacementsHub() {
  const queryClient = useQueryClient();
  const statusId = useId();
  const guaranteeId = useId();
  const jobIdInput = useId();
  const fromId = useId();
  const toId = useId();
  const searchId = useId();

  const [mine, setMine] = useState<boolean>(false);
  const [status, setStatus] = useState<StatusFilter>("");
  const [guaranteeState, setGuaranteeState] = useState<GuaranteeFilter>("");
  const [jobId, setJobId] = useState<string>("");
  const [fromDate, setFromDate] = useState<string>("");
  const [toDate, setToDate] = useState<string>("");
  const [q, setQ] = useState<string>("");
  const [page, setPage] = useState<number>(1);
  const [profileAppId, setProfileAppId] = useState<string | null>(null);
  const [completingItem, setCompletingItem] = useState<PlacementListItem | null>(null);
  const [exporting, setExporting] = useState<boolean>(false);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const jobs = useQuery({
    queryKey: ["placements-hub-jobs"],
    queryFn: ({ signal }) =>
      api<{ items: Job[]; total: number }>("/jobs?page_size=100", { signal }),
    retry: false,
  });

  const filterParams = useMemo(() => {
    const params = new URLSearchParams({
      mine: String(mine),
    });
    if (status) params.set("status", status);
    if (guaranteeState) params.set("guarantee_state", guaranteeState);
    if (jobId) params.set("job_id", jobId);
    if (fromDate) params.set("from", fromDate);
    if (toDate) params.set("to", addDaysToIsoDate(toDate, 1));
    if (q.trim()) params.set("q", q.trim());
    return params;
  }, [mine, status, guaranteeState, jobId, fromDate, toDate, q]);

  const queryString = useMemo(() => {
    const params = new URLSearchParams(filterParams);
    params.set("page", String(page));
    params.set("page_size", String(PAGE_SIZE));
    return params.toString();
  }, [filterParams, page]);

  const placements = useQuery({
    queryKey: ["placements-hub", queryString],
    queryFn: ({ signal }) => api<PlacementListResponse>(`/placements?${queryString}`, { signal }),
    retry: false,
  });

  function resetFilters() {
    setMine(false);
    setStatus("");
    setGuaranteeState("");
    setJobId("");
    setFromDate("");
    setToDate("");
    setQ("");
    setPage(1);
  }

  async function downloadExcel() {
    if (exporting) return;
    setExporting(true);
    try {
      const blob = await api<Blob>(`/placements/export.xlsx?${filterParams.toString()}`, {
        responseType: "blob",
      });
      if (!mounted.current) return;
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `nhan-viec-bao-hanh-${vietnamDateString()}.xlsx`;
      anchor.style.display = "none";
      document.body.append(anchor);
      anchor.click();
      anchor.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      if (mounted.current) {
        toast.error(err instanceof ApiError ? err.message : t("ranking.exportError"));
      }
    } finally {
      if (mounted.current) setExporting(false);
    }
  }

  async function confirmComplete() {
    if (!completingItem) return;
    try {
      await api(`/placements/${completingItem.id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: "completed" }),
      });
      toast.success(t("placements.completeSuccess"));
      await queryClient.invalidateQueries({ queryKey: ["placements-hub"] });
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t("placements.completeError"));
      throw err;
    }
  }

  const total = placements.data?.total ?? 0;
  const summary = placements.data?.summary;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("placements.title")}
        description={t("placements.description")}
        action={
          <Button
            type="button"
            variant="outline"
            disabled={exporting || total === 0}
            onClick={() => void downloadExcel()}
          >
            {exporting ? t("ranking.exporting") : t("ranking.export")}
          </Button>
        }
      />

      {summary && (
        <section
          aria-label={t("placements.summaryTotal")}
          className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
        >
          <div className="rounded-xl border bg-card p-5">
            <p className="text-xs font-medium text-muted-foreground">
              {t("placements.summaryTotal")}
            </p>
            <p className="mt-2 text-2xl font-semibold">{numberFmt.format(summary.total_count)}</p>
            <p className="mt-1 text-xs text-muted-foreground">
              {t("placements.summaryTotalSub")
                .replace("{active}", numberFmt.format(summary.active_count))
                .replace("{completed}", numberFmt.format(summary.completed_count))}
            </p>
          </div>
          <button
            type="button"
            className="rounded-xl border bg-card p-5 text-left transition-colors hover:bg-secondary/60"
            onClick={() => {
              setGuaranteeState((prev) => (prev === "expiring" ? "" : "expiring"));
              setPage(1);
            }}
          >
            <p className="text-xs font-medium text-muted-foreground">
              {t("placements.summaryExpiring")}
            </p>
            <p
              className={
                summary.expiring_soon_count > 0
                  ? "mt-2 text-2xl font-semibold text-amber-600"
                  : "mt-2 text-2xl font-semibold"
              }
            >
              {numberFmt.format(summary.expiring_soon_count)}
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              {t("placements.summaryExpiringHint")}
            </p>
          </button>
          <div className="rounded-xl border bg-card p-5">
            <p className="text-xs font-medium text-muted-foreground">
              {t("placements.summaryLeft")}
            </p>
            <p className="mt-2 text-2xl font-semibold">
              {numberFmt.format(summary.left_in_guarantee_count)}
            </p>
          </div>
          <div className="rounded-xl border bg-card p-5">
            <p className="text-xs font-medium text-muted-foreground">
              {t("placements.summaryFee")}
            </p>
            <p className="mt-2 text-2xl font-semibold">
              {currencyFmt.format(summary.total_fee_amount)}
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              {t("placements.summaryFeeSub")
                .replace("{known}", numberFmt.format(summary.known_fee_count))
                .replace("{missing}", numberFmt.format(summary.missing_fee_count))}
            </p>
          </div>
        </section>
      )}

      <section
        aria-label={t("placements.title")}
        className="space-y-4 rounded-xl border bg-card p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              variant={mine ? "default" : "outline"}
              onClick={() => {
                setMine(true);
                setPage(1);
              }}
            >
              {t("placements.mine")}
            </Button>
            <Button
              type="button"
              size="sm"
              variant={!mine ? "default" : "outline"}
              onClick={() => {
                setMine(false);
                setPage(1);
              }}
            >
              {t("placements.allScope")}
            </Button>
          </div>
          <Button type="button" size="sm" variant="ghost" onClick={resetFilters}>
            {t("placements.resetFilters")}
          </Button>
        </div>

        <div className="grid gap-3 md:grid-cols-3 lg:grid-cols-6">
          <div className="space-y-1">
            <label htmlFor={statusId} className="text-xs font-medium text-muted-foreground">
              {t("placements.statusFilter")}
            </label>
            <select
              id={statusId}
              className="h-10 w-full rounded-md border bg-background px-2 text-sm"
              value={status}
              onChange={(e) => {
                setStatus(e.target.value as StatusFilter);
                setPage(1);
              }}
            >
              <option value="">{t("placements.allStatuses")}</option>
              <option value="active">{t("recruitment.placement.active")}</option>
              <option value="completed">{t("recruitment.placement.completed")}</option>
              <option value="left_in_guarantee">
                {t("recruitment.placement.left_in_guarantee")}
              </option>
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor={guaranteeId} className="text-xs font-medium text-muted-foreground">
              {t("placements.guaranteeFilter")}
            </label>
            <select
              id={guaranteeId}
              className="h-10 w-full rounded-md border bg-background px-2 text-sm"
              value={guaranteeState}
              onChange={(e) => {
                setGuaranteeState(e.target.value as GuaranteeFilter);
                setPage(1);
              }}
            >
              <option value="">{t("placements.allGuarantees")}</option>
              <option value="expiring">{t("placements.guaranteeExpiring")}</option>
              <option value="expired">{t("placements.guaranteeExpired")}</option>
              <option value="in_guarantee">{t("placements.guaranteeInProgress")}</option>
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor={jobIdInput} className="text-xs font-medium text-muted-foreground">
              {t("placements.jobFilter")}
            </label>
            <select
              id={jobIdInput}
              className="h-10 w-full rounded-md border bg-background px-2 text-sm"
              value={jobId}
              onChange={(e) => {
                setJobId(e.target.value);
                setPage(1);
              }}
            >
              <option value="">{t("placements.allJobs")}</option>
              {jobs.data?.items.map((job) => (
                <option key={job.id} value={job.id}>
                  {job.title}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor={fromId} className="text-xs font-medium text-muted-foreground">
              {t("placements.fromDate")}
            </label>
            <Input
              id={fromId}
              type="date"
              value={fromDate}
              onChange={(e) => {
                setFromDate(e.target.value);
                setPage(1);
              }}
            />
          </div>
          <div className="space-y-1">
            <label htmlFor={toId} className="text-xs font-medium text-muted-foreground">
              {t("placements.toDate")}
            </label>
            <Input
              id={toId}
              type="date"
              value={toDate}
              onChange={(e) => {
                setToDate(e.target.value);
                setPage(1);
              }}
            />
          </div>
          <div className="space-y-1">
            <label htmlFor={searchId} className="text-xs font-medium text-muted-foreground">
              {t("placements.searchLabel")}
            </label>
            <Input
              id={searchId}
              value={q}
              maxLength={200}
              placeholder={t("placements.searchPlaceholder")}
              onChange={(e) => {
                setQ(e.target.value);
                setPage(1);
              }}
            />
          </div>
        </div>
      </section>

      <QueryFeedback
        pending={placements.isPending}
        error={placements.error}
        retry={() => {
          void placements.refetch();
        }}
      />

      {placements.data && !placements.isError && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
            <p className="font-medium text-muted-foreground">
              {t("placements.totalCount").replace("{count}", numberFmt.format(total))}
            </p>
            <p className="text-xs text-muted-foreground">{t("recruitment.timezone")}</p>
          </div>

          {summary && summary.expiring_soon_count > 0 && guaranteeState !== "expiring" && (
            <div
              role="status"
              className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-950"
            >
              <span>
                {t("placements.expiringBanner").replace(
                  "{count}",
                  numberFmt.format(summary.expiring_soon_count),
                )}
              </span>
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => {
                  setGuaranteeState("expiring");
                  setPage(1);
                }}
              >
                {t("placements.expiringAction")}
              </Button>
            </div>
          )}

          {placements.data.items.length === 0 ? (
            <EmptyState
              title={t("placements.emptyTitle")}
              description={t("placements.emptyDescription")}
              action={
                <Button type="button" variant="outline" onClick={resetFilters}>
                  {t("placements.resetFilters")}
                </Button>
              }
            />
          ) : (
            <div className="overflow-x-auto rounded-xl border bg-card">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>{t("placements.colCandidate")}</TableHead>
                    <TableHead>{t("placements.colJobUnit")}</TableHead>
                    <TableHead>{t("placements.colOwner")}</TableHead>
                    <TableHead>{t("placements.colStartDate")}</TableHead>
                    <TableHead>{t("placements.colGuarantee")}</TableHead>
                    <TableHead>{t("placements.colStatus")}</TableHead>
                    <TableHead className="text-right">{t("placements.colCompensation")}</TableHead>
                    <TableHead className="text-right">{t("placements.colActions")}</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {placements.data.items.map((item) => (
                    <TableRow key={item.id}>
                      <TableCell className="font-medium">
                        <Button
                          type="button"
                          variant="link"
                          className="h-auto p-0 text-left font-semibold"
                          onClick={() => setProfileAppId(item.application_id)}
                        >
                          {item.candidate_name}
                        </Button>
                      </TableCell>
                      <TableCell>
                        <div className="space-y-0.5">
                          <Link
                            href={`/jobs/${item.job_id}`}
                            className="block font-medium underline hover:text-primary"
                          >
                            {item.job_title}
                          </Link>
                          <p className="text-xs text-muted-foreground">{item.hiring_unit_name}</p>
                        </div>
                      </TableCell>
                      <TableCell className="text-sm">{item.owner_name}</TableCell>
                      <TableCell className="whitespace-nowrap text-sm">
                        {formatViDate(item.start_date)}
                      </TableCell>
                      <TableCell className="whitespace-nowrap text-sm">
                        <div className="space-y-1">
                          <div>{formatViDate(item.guarantee_until)}</div>
                          {item.guarantee_alert === "expiring" &&
                            item.guarantee_days_left !== null && (
                              <Badge variant="outline" className="border-amber-500 text-amber-800">
                                {item.guarantee_days_left === 0
                                  ? t("placements.alertExpiringToday")
                                  : t("placements.alertExpiringDays").replace(
                                      "{days}",
                                      String(item.guarantee_days_left),
                                    )}
                              </Badge>
                            )}
                          {item.guarantee_alert === "expired" &&
                            item.guarantee_days_left !== null && (
                              <Badge variant="destructive">
                                {t("placements.alertExpiredDays").replace(
                                  "{days}",
                                  String(Math.abs(item.guarantee_days_left)),
                                )}
                              </Badge>
                            )}
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge variant={statusBadgeVariant[item.status]}>
                          {t(statusLabelKeys[item.status])}
                        </Badge>
                      </TableCell>
                      <TableCell className="whitespace-nowrap text-right text-sm">
                        <div className="space-y-0.5">
                          <div>
                            {`${t("placements.offerPrefix")} ${
                              item.offer_salary !== null
                                ? currencyFmt.format(item.offer_salary)
                                : t("ops.na")
                            }`}
                          </div>
                          <div className="font-medium">
                            {`${t("placements.feePrefix")} ${
                              item.fee_amount !== null
                                ? currencyFmt.format(item.fee_amount)
                                : t("ops.na")
                            }`}
                          </div>
                        </div>
                      </TableCell>
                      <TableCell className="whitespace-nowrap text-right">
                        <div className="flex justify-end gap-2">
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() => setProfileAppId(item.application_id)}
                          >
                            {t("interviews.viewProfile")}
                          </Button>
                          {item.status === "active" && (
                            <Button
                              type="button"
                              size="sm"
                              variant="default"
                              onClick={() => setCompletingItem(item)}
                            >
                              {t("placements.markCompleted")}
                            </Button>
                          )}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}

          {totalPages > 1 && (
            <div className="flex items-center justify-between pt-2">
              <p className="text-sm text-muted-foreground">
                {t("placements.pageSummary")
                  .replace("{page}", String(page))
                  .replace("{totalPages}", String(totalPages))}
              </p>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant="outline"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                >
                  {t("common.previous")}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                >
                  {t("common.next")}
                </Button>
              </div>
            </div>
          )}
        </>
      )}

      <ConfirmDialog
        open={Boolean(completingItem)}
        onOpenChange={(open) => {
          if (!open) setCompletingItem(null);
        }}
        title={t("placements.completeTitle")}
        description={t("placements.completeDescription").replace(
          "{name}",
          completingItem?.candidate_name ?? "",
        )}
        confirmLabel={t("placements.markCompleted")}
        onConfirm={confirmComplete}
      />

      <Sheet
        open={Boolean(profileAppId)}
        onOpenChange={(open) => {
          if (!open) {
            setProfileAppId(null);
            void queryClient.invalidateQueries({ queryKey: ["placements-hub"] });
          }
        }}
      >
        <SheetContent className="w-[95vw] max-w-[1200px] overflow-y-auto sm:max-w-[1200px]">
          <SheetTitle>{t("overview.viewProfile")}</SheetTitle>
          <SheetDescription>{t("profile.description")}</SheetDescription>
          {profileAppId && <CandidateProfile key={profileAppId} applicationId={profileAppId} />}
        </SheetContent>
      </Sheet>
    </div>
  );
}
