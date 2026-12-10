"use client";

import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/components/auth-provider";
import { PageHeader } from "@/components/page-header";
import { QueryFeedback } from "@/components/query-feedback";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { api, ApiError } from "@/lib/api";
import {
  reportDraftPending,
  reportDraftPeriod,
  type ReportDraft,
  type ReportDraftKind,
  type ReportDraftList,
  type ReportDraftOptions,
} from "@/lib/report-draft-types";
import { vietnamTime } from "@/lib/task-types";
import { t } from "@/i18n/vi";

const base = "/report-drafts";
const snapshotKeys = [
  "new_cvs",
  "screened",
  "submitted",
  "interviews",
  "offers",
  "placements",
  "overdue_jobs",
] as const;

function Snapshot({ report }: { report: ReportDraft }) {
  return (
    <section aria-label={t("reportDrafts.snapshot")} className="space-y-3">
      <h3 className="font-medium">{t("reportDrafts.snapshot")}</h3>
      <p className="text-sm text-muted-foreground">
        {t("reportDrafts.snapshotHint")} {vietnamTime(report.as_of)}
      </p>
      <p className="rounded-md bg-muted p-3 text-sm">{t("reports.draft")}</p>
      <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {snapshotKeys.map((key) => (
          <div className="rounded-md border p-3" key={key}>
            <dt className="text-sm text-muted-foreground">{t(`reportDrafts.snapshot.${key}`)}</dt>
            <dd className="mt-1 text-xl font-semibold">
              {report.snapshot[key].toLocaleString("vi-VN")}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

export function ReportDrafts() {
  const { user } = useAuth();
  if (!user || (user.role !== "admin" && user.role !== "lead")) return null;
  return (
    <DraftsView
      key={`${user.id}:${user.role}`}
      scope={`${user.id}:${user.role}`}
      userId={user.id}
    />
  );
}

function DraftsView({ scope, userId }: { scope: string; userId: string }) {
  const client = useQueryClient();
  const [selected, setSelected] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [kind, setKind] = useState<ReportDraftKind>("daily");
  const [date, setDate] = useState("");
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const request = useRef<AbortController | null>(null);
  const listPrefix = ["report-drafts", scope];
  const listKey = [...listPrefix, page];
  const detailKey = ["report-draft", scope, selected];
  const list = useQuery({
    queryKey: listKey,
    queryFn: ({ signal }) => api<ReportDraftList>(`${base}?page=${page}&page_size=20`, { signal }),
    retry: false,
    refetchInterval: (query) => (query.state.data?.items.some(reportDraftPending) ? 3000 : false),
  });
  const options = useQuery({
    queryKey: ["report-draft-options", scope],
    queryFn: ({ signal }) => api<ReportDraftOptions>(`${base}/options`, { signal }),
    retry: false,
  });
  const detail = useQuery({
    queryKey: detailKey,
    queryFn: ({ signal }) => api<ReportDraft>(`${base}/${selected}`, { signal }),
    enabled: selected !== null,
    retry: false,
    refetchInterval: (query) =>
      query.state.data && reportDraftPending(query.state.data) ? 3000 : false,
  });
  useEffect(
    () => () => {
      request.current?.abort();
    },
    [],
  );

  async function create() {
    if (request.current) return;
    const controller = new AbortController();
    request.current = controller;
    setCreating(true);
    setError(null);
    try {
      const result = await api<ReportDraft>(base, {
        method: "POST",
        body: JSON.stringify({ kind, ...(date ? { report_date: date } : {}) }),
        signal: controller.signal,
      });
      if (controller.signal.aborted) return;
      client.setQueryData(["report-draft", scope, result.id], result);
      setSelected(result.id);
      setPage(1);
      void client.invalidateQueries({ queryKey: listPrefix });
    } catch (err) {
      if (!controller.signal.aborted)
        setError(err instanceof ApiError ? err.message : t("api.unknown"));
    } finally {
      if (!controller.signal.aborted) setCreating(false);
      if (request.current === controller) request.current = null;
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader title={t("reportDrafts.title")} description={t("reportDrafts.description")} />
      <form
        className="flex flex-wrap items-end gap-4 rounded-lg border bg-card p-5"
        onSubmit={(event) => {
          event.preventDefault();
          void create();
        }}
      >
        <label className="space-y-2 text-sm">
          <span className="block">{t("reportDrafts.kind")}</span>
          <select
            className="h-9 rounded-md border bg-background px-3"
            value={kind}
            onChange={(event) => setKind(event.target.value as ReportDraftKind)}
            disabled={creating}
          >
            <option value="daily">{t("reportDrafts.kind.daily")}</option>
            <option value="weekly">{t("reportDrafts.kind.weekly")}</option>
          </select>
        </label>
        <label className="space-y-2 text-sm">
          <span className="block">{t("reportDrafts.date")}</span>
          <Input
            type="date"
            value={date}
            onChange={(event) => setDate(event.target.value)}
            disabled={creating}
          />
        </label>
        <Button type="submit" disabled={creating}>
          {creating ? t("common.processing") : t("reportDrafts.create")}
        </Button>
        <p className="basis-full text-sm text-muted-foreground">{t("reportDrafts.dateHint")}</p>
      </form>
      {error && <p role="alert">{error}</p>}
      <QueryFeedback
        pending={list.isPending}
        error={list.error}
        retry={() => void list.refetch()}
      />
      {list.data &&
        !list.isError &&
        (list.data.items.length === 0 ? (
          <p>{t("reportDrafts.empty")}</p>
        ) : (
          <Table aria-label={t("reportDrafts.title")}>
            <TableHeader>
              <TableRow>
                <TableHead>{t("reportDrafts.period")}</TableHead>
                <TableHead>{t("reportDrafts.kind")}</TableHead>
                <TableHead>{t("reportDrafts.status")}</TableHead>
                <TableHead>{t("reportDrafts.action")}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {list.data.items.map((report) => (
                <TableRow
                  key={report.id}
                  data-state={selected === report.id ? "selected" : undefined}
                >
                  <TableCell>{reportDraftPeriod(report)}</TableCell>
                  <TableCell>{t(`reportDrafts.kind.${report.kind}`)}</TableCell>
                  <TableCell>{t(`reportDrafts.status.${report.status}`)}</TableCell>
                  <TableCell>
                    <Button variant="outline" onClick={() => setSelected(report.id)}>
                      {t("reportDrafts.open")}
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        ))}
      {list.data && !list.isError && list.data.total > 20 && (
        <nav
          className="flex items-center justify-between gap-3"
          aria-label={t("reportDrafts.pagination")}
        >
          <Button
            variant="outline"
            disabled={page === 1 || list.isFetching}
            onClick={() => setPage((current) => current - 1)}
          >
            {t("common.previous")}
          </Button>
          <span className="text-sm">
            {t("reportDrafts.page")} {page}
          </span>
          <Button
            variant="outline"
            disabled={page * 20 >= list.data.total || list.isFetching}
            onClick={() => setPage((current) => current + 1)}
          >
            {t("common.next")}
          </Button>
        </nav>
      )}
      {selected && (
        <section
          className="space-y-4 rounded-lg border bg-card p-5"
          aria-label={t("reportDrafts.detail")}
        >
          <h2 className="text-lg font-semibold">{t("reportDrafts.detail")}</h2>
          <QueryFeedback
            pending={detail.isPending}
            error={detail.error}
            retry={() => void detail.refetch()}
          />
          {detail.data && !detail.isError && (
            <DraftReview
              key={`${detail.data.id}:${detail.data.revision}:${detail.data.status}`}
              report={detail.data}
              userId={userId}
              options={options.isError ? undefined : options.data}
              reload={() => void detail.refetch()}
              changed={async (result) => {
                await client.cancelQueries({ queryKey: detailKey });
                client.setQueryData(detailKey, result);
                void client.invalidateQueries({ queryKey: listPrefix });
              }}
            />
          )}
          <QueryFeedback
            pending={options.isPending}
            error={options.error}
            retry={() => void options.refetch()}
          />
        </section>
      )}
    </div>
  );
}

type Confirmation = {
  revision: number;
  text: string;
  emailIds: string[];
  telegram: boolean;
  recipients: string[];
};

function DraftReview({
  report,
  userId,
  options,
  changed,
  reload,
}: {
  report: ReportDraft;
  userId: string;
  options: ReportDraftOptions | undefined;
  changed: (result: ReportDraft) => Promise<void>;
  reload: () => void;
}) {
  const [text, setText] = useState(report.text ?? "");
  const [emailIds, setEmailIds] = useState([userId]);
  const [telegram, setTelegram] = useState(false);
  const [confirmation, setConfirmation] = useState<Confirmation | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [stale, setStale] = useState(false);
  const request = useRef<AbortController | null>(null);
  useEffect(
    () => () => {
      request.current?.abort();
    },
    [],
  );
  const dirty = text !== (report.text ?? "");
  const ready = report.status === "ready";
  const approved = report.status === "approved";
  const editable = ready && !busy && !stale;
  const selectedEmails =
    options?.email_recipients.filter((recipient) => emailIds.includes(recipient.id)) ?? [];
  const sendTelegram = telegram && !!options?.telegram_enabled;
  const canApprove =
    editable && !dirty && !!text.trim() && !!options && (sendTelegram || selectedEmails.length > 0);

  async function mutate(action: "save" | "regenerate" | "approve" | "retry", body: object) {
    if (request.current) return;
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setError(null);
    try {
      const result = await api<ReportDraft>(
        `${base}/${report.id}${action === "save" ? "" : `/${action}`}`,
        {
          method: action === "save" ? "PATCH" : "POST",
          body: JSON.stringify(body),
          signal: controller.signal,
        },
      );
      if (controller.signal.aborted) return;
      setConfirmation(null);
      await changed(result);
    } catch (err) {
      if (controller.signal.aborted) return;
      if (err instanceof ApiError && err.status === 409) {
        setStale(true);
        setConfirmation(null);
        setError(t("reportDrafts.stale"));
      } else setError(err instanceof ApiError ? err.message : t("api.unknown"));
    } finally {
      if (!controller.signal.aborted) setBusy(false);
      if (request.current === controller) request.current = null;
    }
  }

  return (
    <div className="space-y-5">
      <p>
        {t(`reportDrafts.kind.${report.kind}`)}
        {t("common.separator")}
        {reportDraftPeriod(report)}
      </p>
      <p role="status">{t(`reportDrafts.status.${report.status}`)}</p>
      <Snapshot report={report} />
      <section className="space-y-2" aria-label={t("reportDrafts.aiText")}>
        <h3 className="font-medium">{t("reportDrafts.aiText")}</h3>
        <p className="whitespace-pre-wrap break-words rounded-md bg-muted p-3 text-sm">
          {report.ai_text ?? t("reportDrafts.waiting")}
        </p>
      </section>
      <label className="block space-y-2">
        <span className="font-medium">
          {approved ? t("reportDrafts.approvedText") : t("reportDrafts.reviewText")}
        </span>
        <textarea
          maxLength={2000}
          className="min-h-48 w-full rounded-md border bg-background p-3 text-sm disabled:opacity-70"
          value={text}
          readOnly={!editable}
          disabled={busy}
          onChange={(event) => {
            setText(event.target.value);
            setConfirmation(null);
          }}
        />
      </label>
      {!approved && <p className="text-sm text-muted-foreground">{t("reportDrafts.textHint")}</p>}
      {approved && report.approved_at && (
        <p className="text-sm text-muted-foreground">
          {t("reportDrafts.approvedAt")} {vietnamTime(report.approved_at)}
        </p>
      )}
      {error && !confirmation && <p role="alert">{error}</p>}
      {stale && (
        <Button variant="outline" onClick={reload}>
          {t("reportDrafts.reload")}
        </Button>
      )}
      {!approved && (
        <>
          {dirty && (
            <p role="status" className="text-sm">
              {t("reportDrafts.unsaved")}
            </p>
          )}
          <div className="flex flex-wrap gap-3">
            <Button
              variant="outline"
              disabled={!editable || !dirty || !text.trim()}
              onClick={() => void mutate("save", { expected_revision: report.revision, text })}
            >
              {t("reportDrafts.save")}
            </Button>
            <Button
              variant="outline"
              disabled={busy || stale || dirty}
              onClick={() => void mutate("regenerate", { expected_revision: report.revision })}
            >
              {t("reportDrafts.regenerate")}
            </Button>
          </div>
          {(report.status === "pending" || report.status === "generating") && (
            <p className="text-sm text-muted-foreground">{t("reportDrafts.waitHint")}</p>
          )}
          <fieldset className="space-y-3 rounded-md border p-4" disabled={!editable || !options}>
            <legend className="px-1 font-medium">{t("reportDrafts.targets")}</legend>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={sendTelegram}
                disabled={!editable || !options?.telegram_enabled}
                onChange={(event) => setTelegram(event.target.checked)}
              />
              {t("reportDrafts.telegram")}
            </label>
            {!options?.telegram_enabled && (
              <p className="text-sm text-muted-foreground">{t("reportDrafts.telegramDisabled")}</p>
            )}
            <p className="text-sm font-medium">{t("reportDrafts.email")}</p>
            {options?.email_recipients.map((recipient) => (
              <label key={recipient.id} className="flex items-start gap-2 break-all text-sm">
                <input
                  className="mt-1"
                  type="checkbox"
                  checked={emailIds.includes(recipient.id)}
                  onChange={(event) =>
                    setEmailIds((ids) =>
                      event.target.checked
                        ? [...ids, recipient.id]
                        : ids.filter((id) => id !== recipient.id),
                    )
                  }
                />
                <span>{`${recipient.full_name} (${recipient.email})`}</span>
              </label>
            ))}
            <p className="text-sm text-muted-foreground">{t("reportDrafts.targetsHint")}</p>
          </fieldset>
          <Button
            disabled={!canApprove}
            onClick={() =>
              setConfirmation({
                revision: report.revision,
                text,
                emailIds: selectedEmails.map((recipient) => recipient.id),
                telegram: sendTelegram,
                recipients: selectedEmails.map(
                  (recipient) => `${recipient.full_name} (${recipient.email})`,
                ),
              })
            }
          >
            {t("reportDrafts.preview")}
          </Button>
        </>
      )}
      {report.deliveries.length > 0 && (
        <section aria-label={t("reportDrafts.deliveries")} className="space-y-3">
          <h3 className="font-medium">{t("reportDrafts.deliveries")}</h3>
          <ul className="space-y-3">
            {report.deliveries.map((delivery) => (
              <li
                key={delivery.id}
                className="flex flex-wrap items-center gap-3 rounded-md border p-3"
              >
                <span>
                  {t(delivery.channel === "email" ? "reportDrafts.email" : "reportDrafts.telegram")}
                  {delivery.recipient_name
                    ? `${t("common.separator")}${delivery.recipient_name}`
                    : ""}
                </span>
                <span>{t(`reportDrafts.delivery.${delivery.status}`)}</span>
                {delivery.sent_at && (
                  <span className="text-sm">{vietnamTime(delivery.sent_at)}</span>
                )}
                {approved && delivery.status === "failed" && (
                  <Button
                    variant="outline"
                    disabled={busy || stale}
                    onClick={() => void mutate("retry", { delivery_id: delivery.id })}
                  >
                    {t("reportDrafts.retryDelivery")}
                  </Button>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
      <Dialog
        open={confirmation !== null}
        onOpenChange={(open) => {
          if (!open && !busy) setConfirmation(null);
        }}
      >
        <DialogContent
          className="max-h-[90vh] max-w-2xl overflow-y-auto"
          closeDisabled={busy}
          onEscapeKeyDown={(event) => {
            if (busy) event.preventDefault();
          }}
          onPointerDownOutside={(event) => {
            if (busy) event.preventDefault();
          }}
        >
          <DialogHeader>
            <DialogTitle>{t("reportDrafts.confirmTitle")}</DialogTitle>
            <DialogDescription>{t("reportDrafts.confirmHint")}</DialogDescription>
          </DialogHeader>
          {confirmation && (
            <>
              <section aria-label={t("reportDrafts.targets")} className="space-y-2 text-sm">
                <p>
                  {t("reportDrafts.telegram")}
                  {t("common.separator")}
                  {t(confirmation.telegram ? "reportDrafts.selected" : "reportDrafts.notSelected")}
                </p>
                <p className="font-medium">{t("reportDrafts.email")}</p>
                {confirmation.recipients.length > 0 ? (
                  <ul className="list-inside list-disc break-all">
                    {confirmation.recipients.map((recipient) => (
                      <li key={recipient}>{recipient}</li>
                    ))}
                  </ul>
                ) : (
                  <p>{t("reportDrafts.notSelected")}</p>
                )}
              </section>
              <p className="text-sm">
                {t(`reportDrafts.kind.${report.kind}`)}
                {t("common.separator")}
                {reportDraftPeriod(report)}
              </p>
              <Snapshot report={report} />
              <section aria-label={t("reportDrafts.sendText")} className="space-y-2">
                <h3 className="font-medium">{t("reportDrafts.sendText")}</h3>
                <p className="whitespace-pre-wrap break-words rounded-md border p-3 text-sm">
                  {confirmation.text}
                </p>
              </section>
              {error && <p role="alert">{error}</p>}
              <DialogFooter>
                <Button variant="outline" disabled={busy} onClick={() => setConfirmation(null)}>
                  {t("common.cancel")}
                </Button>
                <Button
                  disabled={
                    busy ||
                    !canApprove ||
                    confirmation.revision !== report.revision ||
                    confirmation.text !== text
                  }
                  onClick={() =>
                    void mutate("approve", {
                      expected_revision: confirmation.revision,
                      email_recipient_ids: confirmation.emailIds,
                      send_telegram: confirmation.telegram,
                    })
                  }
                >
                  {busy ? t("common.processing") : t("reportDrafts.approve")}
                </Button>
              </DialogFooter>
            </>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
