"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { CvPreview } from "@/components/cv-preview";
import { PageHeader } from "@/components/page-header";
import { QueryFeedback } from "@/components/query-feedback";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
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
import { t } from "@/i18n/vi";
import { api } from "@/lib/api";
import type { IdentityCheck, ReviewDetail, ReviewList, ReviewReason } from "@/lib/cv-review-types";

const reasons: ReviewReason[] = ["identity", "privacy", "unreadable", "processing"];
const selectClass = "h-10 rounded-md border bg-background px-3 text-sm";
const dateFormat = new Intl.DateTimeFormat("vi-VN", {
  dateStyle: "short",
  timeStyle: "short",
  timeZone: "Asia/Ho_Chi_Minh",
});

function ReviewEditor({ data, onDone }: { data: ReviewDetail; onDone: () => void }) {
  const [text, setText] = useState(data.review_text ?? data.extracted_text ?? "");
  const [dirty, setDirty] = useState(false);
  const [checked, setChecked] = useState(true);
  const [confirmed, setConfirmed] = useState(false);
  const [identity, setIdentity] = useState<IdentityCheck>({
    identity_match: data.identity_match,
    identity_blocked: data.identity_blocked,
  });
  const path = `/cv-review/${data.id}`;
  const check = useMutation({
    mutationFn: () =>
      api<IdentityCheck>(`${path}/identity-check`, {
        method: "POST",
        body: JSON.stringify({ text: dirty ? text : null }),
      }),
    onSuccess: (result) => {
      setIdentity(result);
      setChecked(true);
      setConfirmed(false);
    },
  });
  const save = useMutation({
    mutationFn: () =>
      api(`${path}/retry`, {
        method: "POST",
        body: JSON.stringify({
          expected_revision: data.review_revision,
          text: dirty ? text : null,
          candidate_id: confirmed ? (identity.identity_match?.id ?? null) : null,
          confirm_identity: confirmed,
        }),
      }),
    onSuccess: onDone,
  });
  const match = identity.identity_match;
  const canSubmit =
    checked &&
    !identity.identity_blocked &&
    (!match || confirmed) &&
    !save.isPending &&
    !check.isPending;
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <section className="min-w-0 space-y-3" aria-label={t("review.original")}>
        <h3 className="font-medium">{t("review.original")}</h3>
        <CvPreview file={data} />
        <OriginalDownload file={data} />
      </section>
      <form
        className="min-w-0 space-y-4"
        aria-label={t("review.form")}
        onSubmit={(event) => {
          event.preventDefault();
          if (canSubmit) save.mutate();
        }}
      >
        <p className="rounded-md border bg-muted p-3 text-sm">{t(`review.help.${data.reason}`)}</p>
        <details open={data.reason !== "identity"} className="space-y-3 rounded-md border p-3">
          <summary className="cursor-pointer text-sm font-medium">{t("review.editText")}</summary>
          <label className="block space-y-2 text-sm">
            <span className="font-medium">{t("review.text")}</span>
            <textarea
              className="min-h-48 w-full rounded-md border bg-background p-3"
              value={text}
              maxLength={200000}
              disabled={save.isPending || check.isPending}
              onChange={(event) => {
                setText(event.target.value);
                setDirty(true);
                setChecked(false);
                setConfirmed(false);
              }}
            />
          </label>
          <p className="text-sm text-muted-foreground">{t("review.textHint")}</p>
        </details>
        {!checked && (
          <p role="status" className="text-sm">
            {t("review.checkNeeded")}
          </p>
        )}
        <Button
          type="button"
          variant="outline"
          disabled={check.isPending || save.isPending || (dirty && !text.trim())}
          onClick={() => {
            setChecked(false);
            check.mutate();
          }}
        >
          {t(check.isPending ? "common.processing" : "review.check")}
        </Button>
        {checked && identity.identity_blocked && (
          <p role="alert" className="rounded-md border p-3 text-sm">
            {t("review.blocked")}
          </p>
        )}
        {checked && match && (
          <section className="space-y-3 rounded-md border p-3" aria-label={t("review.match")}>
            <h3 className="font-medium">{t("review.match")}</h3>
            <p className="break-words">{match.full_name}</p>
            <p className="break-words">{match.email}</p>
            <p>{match.phone}</p>
            <label className="flex items-start gap-2 text-sm">
              <input
                type="checkbox"
                checked={confirmed}
                disabled={save.isPending}
                onChange={(event) => setConfirmed(event.target.checked)}
              />
              <span>{t("review.confirmIdentity")}</span>
            </label>
          </section>
        )}
        {(check.isError || save.isError) && (
          <p role="alert" className="text-sm text-destructive">
            {(save.error ?? check.error)?.message}
          </p>
        )}
        <p className="text-sm text-muted-foreground">{t("review.confirmHint")}</p>
        <Button type="submit" disabled={!canSubmit}>
          {t(save.isPending ? "common.processing" : "review.submit")}
        </Button>
      </form>
    </div>
  );
}

function OriginalDownload({ file }: { file: ReviewDetail }) {
  const action = useMutation({
    mutationFn: async () => {
      const blob = await api<Blob>(`/cv-files/${file.id}/download`, { responseType: "blob" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      const extension =
        file.mime_type === "application/pdf"
          ? "pdf"
          : file.mime_type === "image/png"
            ? "png"
            : file.mime_type === "image/jpeg"
              ? "jpg"
              : "docx";
      link.download = `cv-${file.id}.${extension}`;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    },
  });
  return (
    <div>
      <Button
        type="button"
        size="sm"
        variant="outline"
        disabled={action.isPending}
        onClick={() => action.mutate()}
      >
        {t("review.download")}
      </Button>
      {action.isError && (
        <p role="alert" className="text-sm text-destructive">
          {action.error.message}
        </p>
      )}
    </div>
  );
}

function ReviewDialog({ id, close }: { id: string; close: () => void }) {
  const client = useQueryClient();
  const detail = useQuery({
    queryKey: ["cv-review-detail", id],
    queryFn: ({ signal }) => api<ReviewDetail>(`/cv-review/${id}`, { signal }),
    gcTime: 0,
    retry: false,
    refetchOnWindowFocus: false,
  });
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open) close();
      }}
    >
      <DialogContent className="max-h-[92vh] max-w-6xl overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{t("review.dialogTitle")}</DialogTitle>
          <DialogDescription>{t("review.dialogDescription")}</DialogDescription>
        </DialogHeader>
        <QueryFeedback
          pending={detail.isPending}
          error={detail.error}
          retry={() => void detail.refetch()}
        />
        {detail.data && !detail.isError && (
          <ReviewEditor
            key={`${id}-${detail.data.review_revision}`}
            data={detail.data}
            onDone={() => {
              toast.success(t("review.accepted"));
              void client.invalidateQueries({ queryKey: ["cv-review"] });
              close();
            }}
          />
        )}
      </DialogContent>
    </Dialog>
  );
}

export function CvReviewQueue() {
  const [page, setPage] = useState(1);
  const [reason, setReason] = useState<ReviewReason | "">("");
  const [selected, setSelected] = useState<string | null>(null);
  const params = new URLSearchParams({ page: String(page), page_size: "20" });
  if (reason) params.set("reason", reason);
  const query = useQuery({
    queryKey: ["cv-review", page, reason],
    queryFn: ({ signal }) => api<ReviewList>(`/cv-review?${params}`, { signal }),
    refetchInterval: 5000,
  });
  const data = query.data;
  return (
    <div className="space-y-6">
      <PageHeader title={t("review.title")} description={t("review.description")} />
      <label className="flex items-center gap-3 text-sm">
        <span>{t("review.filter")}</span>
        <select
          className={selectClass}
          value={reason}
          onChange={(event) => {
            setReason(event.target.value as ReviewReason | "");
            setPage(1);
          }}
        >
          <option value="">{t("review.allReasons")}</option>
          {reasons.map((value) => (
            <option key={value} value={value}>
              {t(`review.reason.${value}`)}
            </option>
          ))}
        </select>
      </label>
      <QueryFeedback
        pending={query.isPending}
        error={query.error}
        retry={() => void query.refetch()}
      />
      {data &&
        !query.isError &&
        (data.total === 0 ? (
          <p className="rounded-md border bg-card p-6 text-sm">{t("review.empty")}</p>
        ) : (
          <>
            <div className="overflow-x-auto rounded-md border bg-card">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>{t("review.file")}</TableHead>
                    <TableHead>{t("review.job")}</TableHead>
                    <TableHead>{t("review.source")}</TableHead>
                    <TableHead>{t("review.reason")}</TableHead>
                    <TableHead>{t("review.received")}</TableHead>
                    <TableHead>{t("review.action")}</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data.items.map((file) => (
                    <TableRow key={file.id}>
                      <TableCell className="max-w-60 break-words">
                        {file.original_filename ?? t("profile.cv")}
                      </TableCell>
                      <TableCell>{file.job_title ?? t("review.noJob")}</TableCell>
                      <TableCell>
                        {t(
                          file.source === "email" ? "review.source.email" : "review.source.upload",
                        )}
                      </TableCell>
                      <TableCell>{t(`review.reason.${file.reason}`)}</TableCell>
                      <TableCell className="whitespace-nowrap">
                        <time dateTime={file.created_at}>
                          {dateFormat.format(new Date(file.created_at))}
                        </time>
                      </TableCell>
                      <TableCell>
                        <Button size="sm" variant="outline" onClick={() => setSelected(file.id)}>
                          {t("review.open")}
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
            <div className="flex items-center justify-between gap-3 text-sm">
              <span>
                {t("review.total")} {data.total}
              </span>
              <div className="flex items-center gap-3">
                <Button variant="outline" disabled={page <= 1} onClick={() => setPage(page - 1)}>
                  {t("review.previous")}
                </Button>
                <span>
                  {t("review.page")} {page}
                </span>
                <Button
                  variant="outline"
                  disabled={page * data.page_size >= data.total}
                  onClick={() => setPage(page + 1)}
                >
                  {t("review.next")}
                </Button>
              </div>
            </div>
          </>
        ))}
      {selected && <ReviewDialog id={selected} close={() => setSelected(null)} />}
    </div>
  );
}
