"use client";

import { useEffect, useId, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { EmailHtml } from "@/components/email-html";
import { QueryFeedback } from "@/components/query-feedback";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { t } from "@/i18n/vi";
import { api, ApiError } from "@/lib/api";
import type { BulkEmailPreviewResponse, BulkEmailSendResponse } from "@/lib/email-types";

type TemplateChoice = { id: string; name: string };

export function BulkEmailDialog({
  jobId,
  selectedIds,
  open,
  onOpenChange,
  onSent,
}: {
  jobId: string;
  selectedIds: string[];
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSent: (summary: { queued: number; failed: number }) => void;
}) {
  const templateSelectId = useId();
  const subjectInputId = useId();
  const bodyInputId = useId();
  const mounted = useRef(true);
  const busyRef = useRef(false);

  const [templateId, setTemplateId] = useState("");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [customized, setCustomized] = useState(false);
  const [preview, setPreview] = useState<BulkEmailPreviewResponse | null>(null);
  const [activeAppId, setActiveAppId] = useState<string>("");
  const [previewing, setPreviewing] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const firstAppId = selectedIds[0] ?? "";
  const templates = useQuery({
    queryKey: ["bulk-email-templates", firstAppId],
    queryFn: ({ signal }) =>
      api<{ items: TemplateChoice[] }>(
        `/email-messages/templates?application_id=${encodeURIComponent(firstAppId)}`,
        { signal },
      ),
    enabled: open && Boolean(firstAppId),
    retry: false,
  });

  function resetState() {
    setTemplateId("");
    setSubject("");
    setBody("");
    setCustomized(false);
    setPreview(null);
    setActiveAppId("");
    setConfirmOpen(false);
    setError(null);
  }

  function handleOpenChange(next: boolean) {
    if (previewing || busyRef.current) return;
    if (!next) resetState();
    onOpenChange(next);
  }

  async function runPreview() {
    if (!templateId || selectedIds.length === 0 || busyRef.current) return;
    busyRef.current = true;
    setPreviewing(true);
    setError(null);
    try {
      const payload: Record<string, unknown> = {
        application_ids: selectedIds,
        template_id: templateId,
      };
      if (customized) {
        if (subject.trim()) payload.subject = subject;
        if (body.trim()) payload.body = body;
      }
      const res = await api<BulkEmailPreviewResponse>(`/jobs/${jobId}/emails/bulk-preview`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      if (!mounted.current) return;
      setPreview(res);
      setSubject(res.template_subject);
      setBody(res.template_body);
      setActiveAppId(res.ready[0]?.application_id ?? "");
    } catch (err) {
      if (!mounted.current) return;
      setPreview(null);
      setError(err instanceof ApiError ? err.message : t("bulkEmail.error"));
    } finally {
      busyRef.current = false;
      if (mounted.current) setPreviewing(false);
    }
  }

  async function confirmSend() {
    if (!preview || preview.ready.length === 0 || busyRef.current) return;
    busyRef.current = true;
    setError(null);
    try {
      const res = await api<BulkEmailSendResponse>(`/jobs/${jobId}/emails/bulk-send`, {
        method: "POST",
        body: JSON.stringify({
          application_ids: preview.ready.map((item) => item.application_id),
          template_id: preview.template_id,
          subject: preview.template_subject,
          body: preview.template_body,
          confirmed: true,
        }),
      });
      if (!mounted.current) return;
      resetState();
      onOpenChange(false);
      onSent({ queued: res.queued.length, failed: res.failed.length });
    } catch (err) {
      if (mounted.current) {
        setError(err instanceof ApiError ? err.message : t("bulkEmail.error"));
      }
      throw err;
    } finally {
      busyRef.current = false;
    }
  }

  const activeItem =
    preview?.ready.find((item) => item.application_id === activeAppId) ?? preview?.ready[0] ?? null;

  return (
    <>
      <Dialog open={open} onOpenChange={handleOpenChange}>
        <DialogContent
          closeDisabled={previewing}
          className="max-h-[90vh] max-w-3xl overflow-y-auto"
        >
          <DialogHeader>
            <DialogTitle>{t("bulkEmail.title")}</DialogTitle>
            <DialogDescription>
              {t("bulkEmail.description").replace("{count}", String(selectedIds.length))}
            </DialogDescription>
          </DialogHeader>

          <QueryFeedback
            pending={templates.isPending}
            error={templates.error}
            retry={() => {
              void templates.refetch();
            }}
          />

          {templates.data && (
            <div className="space-y-4">
              {templates.data.items.length === 0 ? (
                <p className="text-sm text-muted-foreground">{t("bulkEmail.noTemplates")}</p>
              ) : (
                <>
                  <div className="space-y-1">
                    <label htmlFor={templateSelectId} className="text-sm font-medium">
                      {t("bulkEmail.templateLabel")}
                    </label>
                    <select
                      id={templateSelectId}
                      className="h-10 w-full rounded-md border bg-background px-3 text-sm"
                      value={templateId}
                      disabled={previewing}
                      onChange={(e) => {
                        setTemplateId(e.target.value);
                        setCustomized(false);
                        setSubject("");
                        setBody("");
                        setPreview(null);
                        setActiveAppId("");
                        setError(null);
                      }}
                    >
                      <option value="">{t("bulkEmail.chooseTemplate")}</option>
                      {templates.data.items.map((item) => (
                        <option key={item.id} value={item.id}>
                          {item.name}
                        </option>
                      ))}
                    </select>
                  </div>

                  {templateId && (
                    <>
                      <div className="space-y-2 rounded-md border bg-muted/30 p-3">
                        <div className="space-y-1">
                          <label htmlFor={subjectInputId} className="text-xs font-medium">
                            {t("bulkEmail.subjectLabel")}
                          </label>
                          <Input
                            id={subjectInputId}
                            value={subject}
                            maxLength={500}
                            disabled={previewing}
                            onChange={(e) => {
                              setSubject(e.target.value);
                              setCustomized(true);
                              setPreview(null);
                            }}
                          />
                        </div>
                        <div className="space-y-1">
                          <label htmlFor={bodyInputId} className="text-xs font-medium">
                            {t("bulkEmail.bodyLabel")}
                          </label>
                          <textarea
                            id={bodyInputId}
                            className="min-h-24 w-full rounded-md border bg-background p-2 text-sm"
                            value={body}
                            maxLength={20000}
                            disabled={previewing}
                            onChange={(e) => {
                              setBody(e.target.value);
                              setCustomized(true);
                              setPreview(null);
                            }}
                          />
                        </div>
                        <p className="text-xs text-muted-foreground">
                          {t("bulkEmail.customizeHint")}
                        </p>
                      </div>

                      <Button
                        type="button"
                        variant="outline"
                        disabled={previewing}
                        onClick={() => void runPreview()}
                      >
                        {previewing ? t("bulkEmail.previewing") : t("bulkEmail.previewButton")}
                      </Button>
                    </>
                  )}
                </>
              )}
            </div>
          )}

          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}

          {preview && (
            <div className="space-y-4 border-t pt-4">
              <p role="status" className="text-sm font-medium">
                {t("bulkEmail.summary")
                  .replace("{ready}", String(preview.ready.length))
                  .replace("{skipped}", String(preview.skipped.length))}
              </p>

              {preview.skipped.length > 0 && (
                <div className="space-y-2 rounded-md border border-destructive/40 bg-destructive/5 p-3">
                  <h3 className="text-sm font-medium text-destructive">
                    {t("bulkEmail.skippedTitle")}
                  </h3>
                  <ul className="space-y-1 text-xs">
                    {preview.skipped.map((item) => (
                      <li key={item.application_id} className="flex flex-wrap gap-2">
                        <span className="font-medium">
                          {item.candidate_name || item.application_id}
                        </span>
                        <span className="text-muted-foreground">{item.message}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {preview.ready.length === 0 ? (
                <p className="text-sm text-muted-foreground">{t("bulkEmail.noneReady")}</p>
              ) : (
                <div className="space-y-3">
                  <h3 className="text-sm font-medium">{t("bulkEmail.readyTitle")}</h3>
                  <div className="flex flex-wrap gap-2">
                    {preview.ready.map((item) => (
                      <Button
                        key={item.application_id}
                        type="button"
                        size="sm"
                        variant={
                          activeItem?.application_id === item.application_id ? "default" : "outline"
                        }
                        onClick={() => setActiveAppId(item.application_id)}
                      >
                        {item.candidate_name}
                      </Button>
                    ))}
                  </div>

                  {activeItem && (
                    <div className="space-y-2 rounded-md border p-3 text-sm">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-medium">{`${t("bulkEmail.recipientLabel")}:`}</span>
                        <span>{activeItem.to_email}</span>
                        {activeItem.has_calendar && (
                          <Badge variant="secondary">{t("bulkEmail.calendarAttached")}</Badge>
                        )}
                      </div>
                      <p className="break-words">
                        <span className="font-medium">
                          {`${t("bulkEmail.subjectPreviewLabel")}: `}
                        </span>
                        {activeItem.subject}
                      </p>
                      <EmailHtml html={activeItem.body_html} />
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              disabled={previewing}
              onClick={() => handleOpenChange(false)}
            >
              {t("common.cancel")}
            </Button>
            <Button
              type="button"
              disabled={previewing || !preview || preview.ready.length === 0}
              onClick={() => setConfirmOpen(true)}
            >
              {t("bulkEmail.sendButton").replace("{count}", String(preview?.ready.length ?? 0))}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <ConfirmDialog
        open={confirmOpen}
        onOpenChange={setConfirmOpen}
        title={t("bulkEmail.confirmTitle")}
        description={t("bulkEmail.confirmDescription").replace(
          "{count}",
          String(preview?.ready.length ?? 0),
        )}
        confirmLabel={t("bulkEmail.confirmAction")}
        onConfirm={confirmSend}
      />
    </>
  );
}
