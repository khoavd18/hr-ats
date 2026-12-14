"use client";

import { useId, useMemo, useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CandidateProfile } from "@/components/candidate-profile";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { QueryFeedback } from "@/components/query-feedback";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Sheet, SheetContent, SheetDescription, SheetTitle } from "@/components/ui/sheet";
import { t, type TranslationKey } from "@/i18n/vi";
import { api } from "@/lib/api";
import type { Job } from "@/lib/job-types";

type ActivityTypeValue =
  | "note"
  | "call"
  | "email_sent"
  | "stage_changed"
  | "cv_uploaded"
  | "ai_scored"
  | "ai_feedback"
  | "interview_scheduled"
  | "offer_made"
  | "task_done";

type StageValue =
  "new" | "screening" | "submitted" | "interview" | "offer" | "hired" | "rejected" | "withdrawn";

type AiLevelValue = "high" | "medium" | "low" | "insufficient";

type ActivityMeta = {
  from_stage: StageValue | null;
  to_stage: StageValue | null;
  is_undo: boolean;
  verdict: "agree" | "disagree" | null;
  corrected_level: AiLevelValue | null;
  ai_level: AiLevelValue | null;
  is_merge: boolean;
};

type ActivityFeedItem = {
  id: string;
  type: ActivityTypeValue;
  occurred_at: string;
  actor_id: string | null;
  actor_name: string | null;
  job_id: string | null;
  job_title: string | null;
  application_id: string | null;
  candidate_name: string | null;
  meta: ActivityMeta;
};

type ActivityFeedResponse = {
  items: ActivityFeedItem[];
  total: number;
  type_counts: Record<string, number>;
};

type JobOptionsResponse = {
  users: { id: string; name: string }[];
};

type RangePreset = "today" | "7d" | "30d" | "all";

const PAGE_SIZE = 20;
const numberFmt = new Intl.NumberFormat("vi-VN");

const ACTIVITY_TYPES: ActivityTypeValue[] = [
  "stage_changed",
  "cv_uploaded",
  "ai_scored",
  "ai_feedback",
  "interview_scheduled",
  "offer_made",
  "email_sent",
  "note",
  "call",
  "task_done",
];

const activityLabelKeys: Record<ActivityTypeValue, TranslationKey> = {
  note: "profile.activity.note",
  call: "profile.activity.call",
  email_sent: "profile.activity.email_sent",
  stage_changed: "profile.activity.stage_changed",
  cv_uploaded: "profile.activity.cv_uploaded",
  ai_scored: "profile.activity.ai_scored",
  ai_feedback: "profile.activity.ai_feedback",
  interview_scheduled: "profile.activity.interview_scheduled",
  offer_made: "profile.activity.offer_made",
  task_done: "profile.activity.task_done",
};

const stageLabelKeys: Record<StageValue, TranslationKey> = {
  new: "stage.new",
  screening: "stage.screening",
  submitted: "stage.submitted",
  interview: "stage.interview",
  offer: "stage.offer",
  hired: "stage.hired",
  rejected: "stage.rejected",
  withdrawn: "stage.withdrawn",
};

const aiLevelLabelKeys: Record<AiLevelValue, TranslationKey> = {
  high: "ai.high",
  medium: "ai.medium",
  low: "ai.low",
  insufficient: "ai.insufficient",
};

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

function formatVietnamTime(isoTimestamp: string): string {
  return new Intl.DateTimeFormat("vi-VN", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    timeZone: "Asia/Ho_Chi_Minh",
  }).format(new Date(isoTimestamp));
}

function describeActivity(item: ActivityFeedItem): string | null {
  const { type, meta } = item;
  if (type === "stage_changed" && meta.to_stage) {
    if (meta.from_stage) {
      return t("activities.stageTransition")
        .replace("{from}", t(stageLabelKeys[meta.from_stage]))
        .replace("{to}", t(stageLabelKeys[meta.to_stage]));
    }
    return t("activities.stageEntered").replace("{to}", t(stageLabelKeys[meta.to_stage]));
  }
  if (type === "ai_feedback" && meta.verdict) {
    if (meta.verdict === "agree") return t("activities.feedbackAgree");
    if (meta.corrected_level) {
      return t("activities.feedbackDisagree").replace(
        "{level}",
        t(aiLevelLabelKeys[meta.corrected_level]),
      );
    }
    return t("activities.feedbackDisagreeShort");
  }
  if (type === "ai_scored" && meta.ai_level) {
    return t("activities.scoredLevel").replace("{level}", t(aiLevelLabelKeys[meta.ai_level]));
  }
  if (type === "note" && meta.is_merge) {
    return t("activities.candidateMerged");
  }
  return null;
}

export function ActivitiesHub() {
  const queryClient = useQueryClient();
  const jobIdInput = useId();
  const actorIdInput = useId();
  const typeIdInput = useId();
  const fromId = useId();
  const toId = useId();

  const [preset, setPreset] = useState<RangePreset>("7d");
  const [fromDate, setFromDate] = useState<string>(() => vietnamDateString(-6));
  const [toDate, setToDate] = useState<string>(() => vietnamDateString(0));
  const [mine, setMine] = useState<boolean>(false);
  const [jobId, setJobId] = useState<string>("");
  const [actorId, setActorId] = useState<string>("");
  const [activityType, setActivityType] = useState<"" | ActivityTypeValue>("");
  const [page, setPage] = useState<number>(1);
  const [profileAppId, setProfileAppId] = useState<string | null>(null);

  function applyPreset(next: RangePreset) {
    setPreset(next);
    setPage(1);
    if (next === "today") {
      const today = vietnamDateString(0);
      setFromDate(today);
      setToDate(today);
    } else if (next === "7d") {
      setFromDate(vietnamDateString(-6));
      setToDate(vietnamDateString(0));
    } else if (next === "30d") {
      setFromDate(vietnamDateString(-29));
      setToDate(vietnamDateString(0));
    } else {
      setFromDate("");
      setToDate("");
    }
  }

  function resetFilters() {
    applyPreset("7d");
    setMine(false);
    setJobId("");
    setActorId("");
    setActivityType("");
  }

  const jobs = useQuery({
    queryKey: ["activities-hub-jobs"],
    queryFn: ({ signal }) =>
      api<{ items: Job[]; total: number }>("/jobs?page_size=100", { signal }),
    retry: false,
  });

  const options = useQuery({
    queryKey: ["activities-hub-options"],
    queryFn: ({ signal }) => api<JobOptionsResponse>("/jobs/options", { signal }),
    retry: false,
  });

  const queryString = useMemo(() => {
    const params = new URLSearchParams({
      mine: String(mine),
      page: String(page),
      page_size: String(PAGE_SIZE),
    });
    if (fromDate) params.set("from", fromDate);
    if (toDate) params.set("to", addDaysToIsoDate(toDate, 1));
    if (jobId) params.set("job_id", jobId);
    if (actorId && !mine) params.set("actor_id", actorId);
    if (activityType) params.set("type", activityType);
    return params.toString();
  }, [mine, page, fromDate, toDate, jobId, actorId, activityType]);

  const feed = useQuery({
    queryKey: ["activities-hub", queryString],
    queryFn: ({ signal }) => api<ActivityFeedResponse>(`/activities?${queryString}`, { signal }),
    retry: false,
  });

  const grouped = useMemo(() => {
    const map = new Map<string, ActivityFeedItem[]>();
    for (const item of feed.data?.items ?? []) {
      const key = vietnamDayKey(item.occurred_at);
      const bucket = map.get(key);
      if (bucket) bucket.push(item);
      else map.set(key, [item]);
    }
    return Array.from(map.entries());
  }, [feed.data?.items]);

  const total = feed.data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const allTypesTotal = useMemo(
    () => Object.values(feed.data?.type_counts ?? {}).reduce((sum, count) => sum + count, 0),
    [feed.data?.type_counts],
  );

  return (
    <div className="space-y-6">
      <PageHeader title={t("activities.title")} description={t("activities.description")} />

      <section
        aria-label={t("activities.title")}
        className="space-y-4 rounded-xl border bg-card p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            {(
              [
                ["today", "activities.rangeToday"],
                ["7d", "activities.range7d"],
                ["30d", "activities.range30d"],
                ["all", "activities.rangeAll"],
              ] as const
            ).map(([option, key]) => (
              <Button
                key={option}
                type="button"
                size="sm"
                variant={preset === option ? "default" : "outline"}
                onClick={() => applyPreset(option)}
              >
                {t(key)}
              </Button>
            ))}
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              variant={!mine ? "default" : "outline"}
              onClick={() => {
                setMine(false);
                setPage(1);
              }}
            >
              {t("activities.scopeAll")}
            </Button>
            <Button
              type="button"
              size="sm"
              variant={mine ? "default" : "outline"}
              onClick={() => {
                setMine(true);
                setActorId("");
                setPage(1);
              }}
            >
              {t("activities.scopeMine")}
            </Button>
            <Button type="button" size="sm" variant="ghost" onClick={resetFilters}>
              {t("activities.resetFilters")}
            </Button>
          </div>
        </div>

        <div className="grid gap-3 md:grid-cols-3 lg:grid-cols-5">
          <div className="space-y-1">
            <label htmlFor={jobIdInput} className="text-xs font-medium text-muted-foreground">
              {t("activities.jobFilter")}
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
              <option value="">{t("activities.allJobs")}</option>
              {jobs.data?.items.map((job) => (
                <option key={job.id} value={job.id}>
                  {job.title}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor={actorIdInput} className="text-xs font-medium text-muted-foreground">
              {t("activities.actorFilter")}
            </label>
            <select
              id={actorIdInput}
              disabled={mine}
              className="h-10 w-full rounded-md border bg-background px-2 text-sm disabled:opacity-50"
              value={actorId}
              onChange={(e) => {
                setActorId(e.target.value);
                setPage(1);
              }}
            >
              <option value="">{t("activities.allActors")}</option>
              {options.data?.users.map((user) => (
                <option key={user.id} value={user.id}>
                  {user.name}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor={typeIdInput} className="text-xs font-medium text-muted-foreground">
              {t("activities.typeFilter")}
            </label>
            <select
              id={typeIdInput}
              className="h-10 w-full rounded-md border bg-background px-2 text-sm"
              value={activityType}
              onChange={(e) => {
                setActivityType(e.target.value as "" | ActivityTypeValue);
                setPage(1);
              }}
            >
              <option value="">{t("activities.allTypes")}</option>
              {ACTIVITY_TYPES.map((code) => (
                <option key={code} value={code}>
                  {t(activityLabelKeys[code])}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor={fromId} className="text-xs font-medium text-muted-foreground">
              {t("activities.fromDate")}
            </label>
            <Input
              id={fromId}
              type="date"
              value={fromDate}
              onChange={(e) => {
                setFromDate(e.target.value);
                setPreset("all");
                setPage(1);
              }}
            />
          </div>
          <div className="space-y-1">
            <label htmlFor={toId} className="text-xs font-medium text-muted-foreground">
              {t("activities.toDate")}
            </label>
            <Input
              id={toId}
              type="date"
              value={toDate}
              onChange={(e) => {
                setToDate(e.target.value);
                setPreset("all");
                setPage(1);
              }}
            />
          </div>
        </div>

        {feed.data && allTypesTotal > 0 && (
          <div className="flex flex-wrap gap-2 pt-1">
            <Button
              type="button"
              size="sm"
              variant={activityType === "" ? "default" : "outline"}
              onClick={() => {
                setActivityType("");
                setPage(1);
              }}
            >
              {`${t("activities.allTypes")} (${numberFmt.format(allTypesTotal)})`}
            </Button>
            {ACTIVITY_TYPES.filter((code) => (feed.data.type_counts[code] ?? 0) > 0).map((code) => (
              <Button
                key={code}
                type="button"
                size="sm"
                variant={activityType === code ? "default" : "outline"}
                onClick={() => {
                  setActivityType((prev) => (prev === code ? "" : code));
                  setPage(1);
                }}
              >
                {`${t(activityLabelKeys[code])} (${numberFmt.format(feed.data.type_counts[code] ?? 0)})`}
              </Button>
            ))}
          </div>
        )}
      </section>

      <QueryFeedback
        pending={feed.isPending}
        error={feed.error}
        retry={() => {
          void feed.refetch();
        }}
      />

      {feed.data && !feed.isError && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
            <p className="font-medium text-muted-foreground">
              {t("activities.totalCount").replace("{count}", numberFmt.format(total))}
            </p>
            <p className="text-xs text-muted-foreground">{t("recruitment.timezone")}</p>
          </div>

          {grouped.length === 0 ? (
            <EmptyState
              title={t("activities.emptyTitle")}
              description={t("activities.emptyDescription")}
              action={
                <Button type="button" variant="outline" onClick={resetFilters}>
                  {t("activities.resetFilters")}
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
                  <div className="space-y-2">
                    {items.map((item) => {
                      const summaryText = describeActivity(item);
                      return (
                        <article
                          key={item.id}
                          className="flex flex-wrap items-start justify-between gap-3 rounded-xl border bg-card p-4 shadow-xs"
                        >
                          <div className="min-w-0 space-y-1.5">
                            <div className="flex flex-wrap items-center gap-2">
                              <time
                                dateTime={item.occurred_at}
                                className="text-sm font-semibold text-foreground"
                              >
                                {formatVietnamTime(item.occurred_at)}
                              </time>
                              <Badge variant="secondary">{t(activityLabelKeys[item.type])}</Badge>
                              {item.meta.is_undo && (
                                <Badge variant="outline">{t("activities.undoBadge")}</Badge>
                              )}
                              <span className="text-xs text-muted-foreground">
                                {`${t("activities.actorPrefix")} ${
                                  item.actor_name ?? t("activities.systemActor")
                                }`}
                              </span>
                            </div>

                            {summaryText && (
                              <p className="text-sm font-medium text-foreground">{summaryText}</p>
                            )}

                            {(item.candidate_name || item.job_title) && (
                              <div className="flex flex-wrap items-center gap-2 text-sm">
                                {item.candidate_name &&
                                  (item.application_id ? (
                                    <Button
                                      type="button"
                                      variant="link"
                                      className="h-auto p-0 font-semibold"
                                      onClick={() => setProfileAppId(item.application_id)}
                                    >
                                      {item.candidate_name}
                                    </Button>
                                  ) : (
                                    <span className="font-medium">{item.candidate_name}</span>
                                  ))}
                                {item.candidate_name && item.job_title && (
                                  <span className="text-muted-foreground">
                                    {t("common.separator")}
                                  </span>
                                )}
                                {item.job_title && item.job_id && (
                                  <Link
                                    href={`/jobs/${item.job_id}`}
                                    className="text-muted-foreground underline hover:text-foreground"
                                  >
                                    {item.job_title}
                                  </Link>
                                )}
                              </div>
                            )}
                          </div>

                          {item.application_id && (
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              onClick={() => setProfileAppId(item.application_id)}
                            >
                              {t("interviews.viewProfile")}
                            </Button>
                          )}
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
                {t("activities.pageSummary")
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
        open={Boolean(profileAppId)}
        onOpenChange={(open) => {
          if (!open) {
            setProfileAppId(null);
            void queryClient.invalidateQueries({ queryKey: ["activities-hub"] });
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
