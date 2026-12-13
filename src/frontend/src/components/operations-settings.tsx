"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { PageHeader } from "@/components/page-header";
import { ConnectionDiagnosticsCard } from "@/components/connection-diagnostics-card";
import { useAuth } from "@/components/auth-provider";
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
import type { AiTaskKind, OperationsStatus } from "@/lib/operations-types";

const numberFmt = new Intl.NumberFormat("vi-VN");
const percentFmt = new Intl.NumberFormat("vi-VN", {
  style: "percent",
  maximumFractionDigits: 1,
});
const usdFmt = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 4,
  maximumFractionDigits: 6,
});

const dayChoices = [
  { days: 7, label: "ops.days7" },
  { days: 30, label: "ops.days30" },
  { days: 90, label: "ops.days90" },
] as const;

function taskLabel(task: AiTaskKind): string {
  return t(`ops.task.${task}`);
}

function formatDuration(ms: number | null): string {
  if (ms === null) return t("ops.na");
  return `${numberFmt.format(Math.round(ms))} ${t("ops.unitMs")}`;
}

function formatCost(cost: number | null, configured: boolean): string {
  if (!configured || cost === null) return t("ops.aiCostUnconfigured");
  return usdFmt.format(cost);
}

export function OperationsSettings() {
  const { user } = useAuth();
  const [days, setDays] = useState<number>(30);

  const status = useQuery({
    queryKey: ["settings-operations", days],
    queryFn: ({ signal }) => api<OperationsStatus>(`/settings/operations?days=${days}`, { signal }),
    enabled: user?.role === "admin",
    retry: false,
  });

  if (user?.role !== "admin") return null;

  const data = status.data;

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("ops.title")}
        description={t("ops.description")}
        action={
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label={t("ops.windowLabel")}
              className="h-10 rounded-md border border-input bg-background px-3 text-sm"
              value={days}
              onChange={(event) => setDays(Number(event.target.value))}
            >
              {dayChoices.map((choice) => (
                <option key={choice.days} value={choice.days}>
                  {t(choice.label)}
                </option>
              ))}
            </select>
            <Button
              variant="outline"
              disabled={status.isFetching}
              onClick={() => void status.refetch()}
            >
              {status.isFetching ? t("common.processing") : t("ops.refresh")}
            </Button>
          </div>
        }
      />

      {status.isPending && <p role="status">{t("common.loading")}</p>}
      {status.isError && (
        <div className="space-y-3">
          <p role="alert">
            {status.error instanceof ApiError ? status.error.message : t("api.unknown")}
          </p>
          <Button variant="outline" onClick={() => void status.refetch()}>
            {t("common.retry")}
          </Button>
        </div>
      )}

      {data && (
        <>
          <section className="space-y-3 rounded-lg border bg-card p-6">
            <h2 className="text-base font-semibold">{t("ops.queuesTitle")}</h2>
            {!data.queues.available ? (
              <p role="alert" className="text-sm text-destructive">
                {t("ops.queuesUnavailable")}
              </p>
            ) : (
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="rounded-md border p-4">
                  <p className="text-sm text-muted-foreground">{t("ops.queueAi")}</p>
                  <p className="mt-1 text-2xl font-semibold">
                    {numberFmt.format(data.queues.ai ?? 0)}
                  </p>
                </div>
                <div className="rounded-md border p-4">
                  <p className="text-sm text-muted-foreground">{t("ops.queueEmail")}</p>
                  <p className="mt-1 text-2xl font-semibold">
                    {numberFmt.format(data.queues.email ?? 0)}
                  </p>
                </div>
                <div className="rounded-md border p-4">
                  <p className="text-sm text-muted-foreground">{t("ops.queueDefault")}</p>
                  <p className="mt-1 text-2xl font-semibold">
                    {numberFmt.format(data.queues.default ?? 0)}
                  </p>
                </div>
              </div>
            )}
          </section>

          <section className="space-y-3 rounded-lg border bg-card p-6">
            <h2 className="text-base font-semibold">{t("ops.pipelinesTitle")}</h2>
            <div className="grid gap-4 md:grid-cols-3">
              <div className="space-y-2 rounded-md border p-4">
                <div className="flex items-center justify-between">
                  <h3 className="font-medium">{t("ops.cvTitle")}</h3>
                  <Badge variant={data.cv_pipeline.needs_review > 0 ? "destructive" : "secondary"}>
                    {`${t("ops.cvNeedsReview")}: ${numberFmt.format(data.cv_pipeline.needs_review)}`}
                  </Badge>
                </div>
                <dl className="space-y-1 text-sm">
                  <div className="flex justify-between">
                    <dt className="text-muted-foreground">{t("ops.cvPending")}</dt>
                    <dd>{numberFmt.format(data.cv_pipeline.pending)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-muted-foreground">{t("ops.cvRunning")}</dt>
                    <dd>{numberFmt.format(data.cv_pipeline.running)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-muted-foreground">{t("ops.cvDone")}</dt>
                    <dd>{numberFmt.format(data.cv_pipeline.done_in_window)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-muted-foreground">{t("ops.cvFailed")}</dt>
                    <dd>{numberFmt.format(data.cv_pipeline.failed_in_window)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-muted-foreground">{t("ops.cvFailureRate")}</dt>
                    <dd>
                      {data.cv_pipeline.failure_rate === null
                        ? t("ops.na")
                        : percentFmt.format(data.cv_pipeline.failure_rate)}
                    </dd>
                  </div>
                </dl>
              </div>

              <div className="space-y-2 rounded-md border p-4">
                <h3 className="font-medium">{t("ops.emailTitle")}</h3>
                <dl className="space-y-1 text-sm">
                  <div className="flex justify-between">
                    <dt className="text-muted-foreground">{t("ops.emailQueued")}</dt>
                    <dd>{numberFmt.format(data.email_pipeline.queued)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-muted-foreground">{t("ops.emailSent")}</dt>
                    <dd>{numberFmt.format(data.email_pipeline.sent_in_window)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-muted-foreground">{t("ops.emailFailed")}</dt>
                    <dd>{numberFmt.format(data.email_pipeline.failed_in_window)}</dd>
                  </div>
                </dl>
              </div>

              <div className="space-y-2 rounded-md border p-4">
                <h3 className="font-medium">{t("ops.webhooksTitle")}</h3>
                <dl className="space-y-1 text-sm">
                  <div className="flex justify-between">
                    <dt className="text-muted-foreground">{t("ops.webhooksPending")}</dt>
                    <dd>{numberFmt.format(data.webhooks.pending)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-muted-foreground">{t("ops.webhooksDelivered")}</dt>
                    <dd>{numberFmt.format(data.webhooks.delivered_in_window)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-muted-foreground">{t("ops.webhooksFailed")}</dt>
                    <dd>{numberFmt.format(data.webhooks.failed_in_window)}</dd>
                  </div>
                </dl>
              </div>
            </div>
          </section>

          <ConnectionDiagnosticsCard />

          <section className="space-y-4 rounded-lg border bg-card p-6">
            <h2 className="text-base font-semibold">{t("ops.aiTitle")}</h2>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <div className="rounded-md border p-4">
                <p className="text-sm text-muted-foreground">{t("ops.aiCalls")}</p>
                <p className="mt-1 text-2xl font-semibold">
                  {numberFmt.format(data.ai_summary.total_calls)}
                </p>
              </div>
              <div className="rounded-md border p-4">
                <p className="text-sm text-muted-foreground">{t("ops.aiFailedCalls")}</p>
                <p className="mt-1 text-2xl font-semibold">
                  {numberFmt.format(data.ai_summary.failed_calls)}
                </p>
              </div>
              <div className="rounded-md border p-4">
                <p className="text-sm text-muted-foreground">{t("ops.aiAvgDuration")}</p>
                <p className="mt-1 text-2xl font-semibold">
                  {formatDuration(data.ai_summary.avg_duration_ms)}
                </p>
              </div>
              <div className="rounded-md border p-4">
                <p className="text-sm text-muted-foreground">{t("ops.aiInputTokens")}</p>
                <p className="mt-1 text-2xl font-semibold">
                  {numberFmt.format(data.ai_summary.total_input_tokens)}
                </p>
              </div>
              <div className="rounded-md border p-4">
                <p className="text-sm text-muted-foreground">{t("ops.aiOutputTokens")}</p>
                <p className="mt-1 text-2xl font-semibold">
                  {numberFmt.format(data.ai_summary.total_output_tokens)}
                </p>
              </div>
              <div className="rounded-md border p-4">
                <p className="text-sm text-muted-foreground">{t("ops.aiCost")}</p>
                <p className="mt-1 text-lg font-semibold">
                  {formatCost(data.ai_summary.estimated_cost_usd, data.pricing_configured)}
                </p>
              </div>
            </div>

            <div className="space-y-2 pt-2">
              <h3 className="text-sm font-semibold">{t("ops.byModelTitle")}</h3>
              <div className="rounded-lg border">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>{t("ops.colTask")}</TableHead>
                      <TableHead>{t("ops.colProvider")}</TableHead>
                      <TableHead>{t("ops.colModel")}</TableHead>
                      <TableHead>{t("ops.colCalls")}</TableHead>
                      <TableHead>{t("ops.colFailed")}</TableHead>
                      <TableHead>{t("ops.colTokens")}</TableHead>
                      <TableHead>{t("ops.colDuration")}</TableHead>
                      <TableHead>{t("ops.colCost")}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {data.ai_by_model.length === 0 && (
                      <TableRow>
                        <TableCell colSpan={8}>{t("ops.byModelEmpty")}</TableCell>
                      </TableRow>
                    )}
                    {data.ai_by_model.map((row) => (
                      <TableRow key={`${row.task}-${row.provider}-${row.model}`}>
                        <TableCell>{taskLabel(row.task)}</TableCell>
                        <TableCell>{row.provider}</TableCell>
                        <TableCell>{row.model}</TableCell>
                        <TableCell>{numberFmt.format(row.calls)}</TableCell>
                        <TableCell>{numberFmt.format(row.failed_calls)}</TableCell>
                        <TableCell>
                          {`${numberFmt.format(row.input_tokens)} / ${numberFmt.format(row.output_tokens)}`}
                        </TableCell>
                        <TableCell>{formatDuration(row.avg_duration_ms)}</TableCell>
                        <TableCell>
                          {formatCost(row.estimated_cost_usd, data.pricing_configured)}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            </div>

            <div className="space-y-2 pt-2">
              <h3 className="text-sm font-semibold">{t("ops.byJobTitle")}</h3>
              <div className="rounded-lg border">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>{t("ops.colJob")}</TableHead>
                      <TableHead>{t("ops.colCalls")}</TableHead>
                      <TableHead>{t("ops.colTokens")}</TableHead>
                      <TableHead>{t("ops.colCost")}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {data.ai_by_job.length === 0 && (
                      <TableRow>
                        <TableCell colSpan={4}>{t("ops.byJobEmpty")}</TableCell>
                      </TableRow>
                    )}
                    {data.ai_by_job.map((row) => (
                      <TableRow key={row.job_id}>
                        <TableCell>{row.job_title}</TableCell>
                        <TableCell>{numberFmt.format(row.calls)}</TableCell>
                        <TableCell>
                          {`${numberFmt.format(row.input_tokens)} / ${numberFmt.format(row.output_tokens)}`}
                        </TableCell>
                        <TableCell>
                          {formatCost(row.estimated_cost_usd, data.pricing_configured)}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
