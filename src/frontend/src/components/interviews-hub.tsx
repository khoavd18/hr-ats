"use client";

import { useId, useMemo, useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { CandidateProfile } from "@/components/candidate-profile";
import { EmptyState } from "@/components/empty-state";
import { InterviewScorecard } from "@/components/interview-scorecard";
import { PageHeader } from "@/components/page-header";
import { QueryFeedback } from "@/components/query-feedback";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Sheet, SheetContent, SheetDescription, SheetTitle } from "@/components/ui/sheet";
import { t, type TranslationKey } from "@/i18n/vi";
import { api, ApiError } from "@/lib/api";
import type { Job } from "@/lib/job-types";
import type { InterviewListItem, InterviewListResponse } from "@/lib/recruitment-types";

type RangePreset = "today" | "week" | "month" | "all";
type ResultFilter = "" | "pending" | "pass" | "fail" | "no_show";

const PAGE_SIZE = 20;
const MEET_RE = /^https:\/\/meet\.google\.com\/[a-z]{3}-[a-z]{4}-[a-z]{3}$/;

function vietnamDateString(offsetDays = 0): string {
  const target = new Date(Date.now() + offsetDays * 86_400_000);
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Ho_Chi_Minh",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(target);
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

function vietnamDayKey(isoTimestamp: string): string {
  const dt = new Date(isoTimestamp);
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Ho_Chi_Minh",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(dt);
  const year = parts.find((p) => p.type === "year")?.value ?? "2026";
  const month = parts.find((p) => p.type === "month")?.value ?? "01";
  const day = parts.find((p) => p.type === "day")?.value ?? "01";
  return `${year}-${month}-${day}`;
}

function formatVietnamDayHeading(dayKey: string): string {
  return new Intl.DateTimeFormat("vi-VN", {
    weekday: "long",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    timeZone: "Asia/Ho_Chi_Minh",
  }).format(new Date(`${dayKey}T00:00:00+07:00`));
}

function formatTimeRange(isoStart: string, durationMinutes: number): string {
  const start = new Date(isoStart);
  const end = new Date(start.getTime() + durationMinutes * 60_000);
  const fmt = new Intl.DateTimeFormat("vi-VN", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    timeZone: "Asia/Ho_Chi_Minh",
  });
  return `${fmt.format(start)} – ${fmt.format(end)}`;
}

function isSafeHttpsUrl(value: string | null): value is string {
  if (!value) return false;
  try {
    const parsed = new URL(value.trim());
    return parsed.protocol === "https:";
  } catch {
    return false;
  }
}

const resultBadgeVariant: Record<
  InterviewListItem["result"],
  "default" | "secondary" | "destructive" | "outline"
> = {
  pending: "secondary",
  pass: "default",
  fail: "destructive",
  no_show: "outline",
};

const resultLabelKeys: Record<InterviewListItem["result"], TranslationKey> = {
  pending: "recruitment.result.pending",
  pass: "recruitment.result.pass",
  fail: "recruitment.result.fail",
  no_show: "recruitment.result.no_show",
};

export function InterviewsHub() {
  const queryClient = useQueryClient();
  const fromId = useId();
  const toId = useId();
  const jobIdInput = useId();
  const resultId = useId();
  const searchId = useId();

  const [preset, setPreset] = useState<RangePreset>("week");
  const [fromDate, setFromDate] = useState<string>(() => vietnamDateString(0));
  const [toDate, setToDate] = useState<string>(() => vietnamDateString(6));
  const [mine, setMine] = useState<boolean>(true);
  const [jobId, setJobId] = useState<string>("");
  const [result, setResult] = useState<ResultFilter>("");
  const [q, setQ] = useState<string>("");
  const [page, setPage] = useState<number>(1);
  const [profileAppId, setProfileAppId] = useState<string | null>(null);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);

  function applyPreset(next: RangePreset) {
    setPreset(next);
    setPage(1);
    if (next === "today") {
      const today = vietnamDateString(0);
      setFromDate(today);
      setToDate(today);
    } else if (next === "week") {
      setFromDate(vietnamDateString(0));
      setToDate(vietnamDateString(6));
    } else if (next === "month") {
      setFromDate(vietnamDateString(0));
      setToDate(vietnamDateString(29));
    } else {
      setFromDate("");
      setToDate("");
    }
  }

  function resetFilters() {
    applyPreset("week");
    setMine(true);
    setJobId("");
    setResult("");
    setQ("");
  }

  const jobs = useQuery({
    queryKey: ["interviews-hub-jobs"],
    queryFn: ({ signal }) =>
      api<{ items: Job[]; total: number }>("/jobs?page_size=100", { signal }),
    retry: false,
  });

  const queryParams = useMemo(() => {
    const params = new URLSearchParams({
      mine: String(mine),
      page: String(page),
      page_size: String(PAGE_SIZE),
    });
    if (fromDate) params.set("from", fromDate);
    // Backend `to` is exclusive Vietnam midnight, so shift inclusive end date by +1 day.
    if (toDate) params.set("to", addDaysToIsoDate(toDate, 1));
    if (jobId) params.set("job_id", jobId);
    if (result) params.set("result", result);
    if (q.trim()) params.set("q", q.trim());
    return params.toString();
  }, [mine, page, fromDate, toDate, jobId, result, q]);

  const interviews = useQuery({
    queryKey: ["interviews-hub", queryParams],
    queryFn: ({ signal }) => api<InterviewListResponse>(`/interviews?${queryParams}`, { signal }),
    retry: false,
  });

  const grouped = useMemo(() => {
    const map = new Map<string, InterviewListItem[]>();
    for (const item of interviews.data?.items ?? []) {
      const key = vietnamDayKey(item.scheduled_at);
      const bucket = map.get(key);
      if (bucket) bucket.push(item);
      else map.set(key, [item]);
    }
    return Array.from(map.entries());
  }, [interviews.data?.items]);

  async function downloadIcs(id: string) {
    setDownloadingId(id);
    try {
      const blob = await api<Blob>(`/interviews/${id}/ics`, { responseType: "blob" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `interview-${id}.ics`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t("interviews.icsError"));
    } finally {
      setDownloadingId(null);
    }
  }

  const total = interviews.data?.total ?? 0;
  const conflictCount = interviews.data?.conflict_count ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="space-y-6">
      <PageHeader title={t("interviews.title")} description={t("interviews.description")} />

      <section
        aria-label={t("interviews.title")}
        className="space-y-4 rounded-xl border bg-card p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            {(["today", "week", "month", "all"] as const).map((option) => (
              <Button
                key={option}
                type="button"
                size="sm"
                variant={preset === option ? "default" : "outline"}
                onClick={() => applyPreset(option)}
              >
                {t(`interviews.range.${option}`)}
              </Button>
            ))}
          </div>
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
              {t("interviews.scope.mine")}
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
              {t("interviews.scope.all")}
            </Button>
          </div>
        </div>

        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-5">
          <div className="space-y-1">
            <label htmlFor={fromId} className="text-xs font-medium text-muted-foreground">
              {t("interviews.fromDate")}
            </label>
            <Input
              id={fromId}
              type="date"
              value={fromDate}
              onChange={(e) => {
                setPreset("all");
                setFromDate(e.target.value);
                setPage(1);
              }}
            />
          </div>
          <div className="space-y-1">
            <label htmlFor={toId} className="text-xs font-medium text-muted-foreground">
              {t("interviews.toDate")}
            </label>
            <Input
              id={toId}
              type="date"
              value={toDate}
              onChange={(e) => {
                setPreset("all");
                setToDate(e.target.value);
                setPage(1);
              }}
            />
          </div>
          <div className="space-y-1">
            <label htmlFor={jobIdInput} className="text-xs font-medium text-muted-foreground">
              {t("interviews.jobFilter")}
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
              <option value="">{t("interviews.allJobs")}</option>
              {jobs.data?.items.map((job) => (
                <option key={job.id} value={job.id}>
                  {job.title}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor={resultId} className="text-xs font-medium text-muted-foreground">
              {t("interviews.resultFilter")}
            </label>
            <select
              id={resultId}
              className="h-10 w-full rounded-md border bg-background px-2 text-sm"
              value={result}
              onChange={(e) => {
                setResult(e.target.value as ResultFilter);
                setPage(1);
              }}
            >
              <option value="">{t("interviews.allResults")}</option>
              <option value="pending">{t("recruitment.result.pending")}</option>
              <option value="pass">{t("recruitment.result.pass")}</option>
              <option value="fail">{t("recruitment.result.fail")}</option>
              <option value="no_show">{t("recruitment.result.no_show")}</option>
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor={searchId} className="text-xs font-medium text-muted-foreground">
              {t("interviews.searchLabel")}
            </label>
            <Input
              id={searchId}
              value={q}
              maxLength={200}
              placeholder={t("interviews.searchPlaceholder")}
              onChange={(e) => {
                setQ(e.target.value);
                setPage(1);
              }}
            />
          </div>
        </div>
      </section>

      <QueryFeedback
        pending={interviews.isPending}
        error={interviews.error}
        retry={() => {
          void interviews.refetch();
        }}
      />

      {interviews.data && !interviews.isError && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
            <p className="font-medium text-muted-foreground">
              {t("interviews.totalCount").replace("{count}", String(total))}
            </p>
            <p className="text-xs text-muted-foreground">{t("recruitment.timezone")}</p>
          </div>

          {conflictCount > 0 && (
            <div
              role="alert"
              className="rounded-lg border border-destructive/40 bg-destructive/10 px-4 py-3 text-sm text-destructive"
            >
              {t("interviews.conflictBanner").replace("{count}", String(conflictCount))}
            </div>
          )}

          {grouped.length === 0 ? (
            <EmptyState
              title={t("interviews.emptyTitle")}
              description={t("interviews.emptyDescription")}
              action={
                <Button type="button" variant="outline" onClick={resetFilters}>
                  {t("interviews.resetFilters")}
                </Button>
              }
            />
          ) : (
            <div className="space-y-6">
              {grouped.map(([dayKey, items]) => (
                <section key={dayKey} className="space-y-3">
                  <h2 className="text-base font-semibold capitalize">
                    {formatVietnamDayHeading(dayKey)}
                  </h2>
                  <div className="space-y-3">
                    {items.map((item) => {
                      const hasMeet = Boolean(
                        item.calendar_meeting_url && MEET_RE.test(item.calendar_meeting_url),
                      );
                      const locationIsHttps = isSafeHttpsUrl(item.location_or_link);
                      return (
                        <article
                          key={item.id}
                          className="space-y-3 rounded-xl border bg-card p-5 shadow-xs"
                        >
                          <div className="flex flex-wrap items-start justify-between gap-3">
                            <div className="min-w-0 space-y-1">
                              <div className="flex flex-wrap items-center gap-2">
                                <time
                                  dateTime={item.scheduled_at}
                                  className="text-sm font-semibold"
                                >
                                  {formatTimeRange(item.scheduled_at, item.duration_minutes)}
                                </time>
                                <span className="text-xs text-muted-foreground">
                                  {`(${item.duration_minutes} ${t("recruitment.minutes")})`}
                                </span>
                                <Badge variant="outline">
                                  {`${t("recruitment.round")} ${item.round}`}
                                </Badge>
                                <Badge variant={resultBadgeVariant[item.result]}>
                                  {t(resultLabelKeys[item.result])}
                                </Badge>
                                {item.has_conflict && (
                                  <Badge variant="destructive">
                                    {t("interviews.conflictBadge")}
                                  </Badge>
                                )}
                                <Badge variant="secondary">
                                  {t("interviews.scorecardsCount").replace(
                                    "{count}",
                                    String(item.scorecard_count),
                                  )}
                                </Badge>
                              </div>

                              <div className="flex flex-wrap items-center gap-2">
                                <Button
                                  type="button"
                                  variant="link"
                                  className="h-auto p-0 text-base font-semibold"
                                  onClick={() => setProfileAppId(item.application_id)}
                                >
                                  {item.candidate_name}
                                </Button>
                                <span className="text-muted-foreground">
                                  {t("common.separator")}
                                </span>
                                <Link
                                  href={`/jobs/${item.job_id}`}
                                  className="text-sm text-muted-foreground underline hover:text-foreground"
                                >
                                  {item.job_title}
                                </Link>
                              </div>
                            </div>

                            <div className="flex flex-wrap items-center gap-2">
                              <Button
                                type="button"
                                size="sm"
                                variant="default"
                                onClick={() => setProfileAppId(item.application_id)}
                              >
                                {t("interviews.viewProfile")}
                              </Button>
                              <Button
                                type="button"
                                size="sm"
                                variant="outline"
                                disabled={downloadingId === item.id}
                                onClick={() => void downloadIcs(item.id)}
                              >
                                {t("recruitment.downloadIcs")}
                              </Button>
                              {hasMeet && item.calendar_meeting_url && (
                                <a
                                  href={item.calendar_meeting_url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="inline-flex h-8 items-center rounded-md border px-3 text-xs font-medium underline hover:bg-secondary"
                                >
                                  {t("interviews.openMeet")}
                                </a>
                              )}
                            </div>
                          </div>

                          <div className="grid gap-2 text-sm text-muted-foreground md:grid-cols-3">
                            <p className="break-words">
                              <span className="font-medium text-foreground">
                                {`${t("interviews.ownerLabel")}: `}
                              </span>
                              {item.owner_name}
                            </p>
                            {item.interviewers.length > 0 && (
                              <p className="break-words">
                                <span className="font-medium text-foreground">
                                  {`${t("interviews.interviewersLabel")}: `}
                                </span>
                                {item.interviewers.join(", ")}
                              </p>
                            )}
                            {item.location_or_link && (
                              <p className="break-words">
                                <span className="font-medium text-foreground">
                                  {`${t("interviews.locationLabel")}: `}
                                </span>
                                {locationIsHttps ? (
                                  <a
                                    href={item.location_or_link.trim()}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="underline"
                                  >
                                    {t("interviews.openLink")}
                                  </a>
                                ) : (
                                  item.location_or_link
                                )}
                              </p>
                            )}
                          </div>

                          <InterviewScorecard interviewId={item.id} round={item.round} />
                        </article>
                      );
                    })}
                  </div>
                </section>
              ))}
            </div>
          )}

          {totalPages > 1 && (
            <div className="flex items-center justify-between pt-2">
              <p className="text-sm text-muted-foreground">
                {t("interviews.pageSummary")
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

      <Sheet
        open={!!profileAppId}
        onOpenChange={(open) => {
          if (!open) {
            setProfileAppId(null);
            void queryClient.invalidateQueries({ queryKey: ["interviews-hub"] });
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
