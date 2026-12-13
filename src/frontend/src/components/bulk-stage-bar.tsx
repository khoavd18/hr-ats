"use client";

import { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { BulkEmailDialog } from "@/components/bulk-email-dialog";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { t } from "@/i18n/vi";
import { api, ApiError } from "@/lib/api";
import { rejectionReasons, type RejectionReason } from "@/lib/pipeline-types";
import { stages, type BulkStageResponse, type Stage } from "@/lib/ranking-types";

export function BulkStageBar({
  jobId,
  selectedIds,
  onClear,
}: {
  jobId: string;
  selectedIds: string[];
  onClear: () => void;
}) {
  const client = useQueryClient();
  const mounted = useRef(true);
  const busyRef = useRef(false);
  const [targetStage, setTargetStage] = useState<Stage>("screening");
  const [busy, setBusy] = useState(false);
  const [rejectOpen, setRejectOpen] = useState(false);
  const [emailOpen, setEmailOpen] = useState(false);
  const [reason, setReason] = useState<RejectionReason | "">("");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [undoableIds, setUndoableIds] = useState<string[]>([]);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  function invalidate() {
    void client.invalidateQueries({ queryKey: ["job-ranking", jobId] });
    void client.invalidateQueries({ queryKey: ["job-pipeline", jobId] });
    void client.invalidateQueries({ queryKey: ["jobs"] });
  }

  async function executeUndo(ids: string[]) {
    if (ids.length === 0 || busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    setErrorMessage(null);
    try {
      const result = await api<BulkStageResponse>(`/jobs/${jobId}/applications/bulk-undo`, {
        method: "POST",
        body: JSON.stringify({ application_ids: ids }),
      });
      if (!mounted.current) return;
      invalidate();
      setUndoableIds([]);
      const undone = result.succeeded.length;
      const failed = result.failed.length;
      const msg =
        failed > 0
          ? t("bulk.undoPartial")
              .replace("{undone}", String(undone))
              .replace("{failed}", String(failed))
          : t("bulk.undone").replace("{count}", String(undone));
      setStatusMessage(msg);
      toast.success(msg);
    } catch (err) {
      if (!mounted.current) return;
      setErrorMessage(err instanceof ApiError ? err.message : t("bulk.error"));
    } finally {
      busyRef.current = false;
      if (mounted.current) setBusy(false);
    }
  }

  async function executeMove(rejectedReason?: RejectionReason) {
    if (selectedIds.length === 0 || busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    setErrorMessage(null);
    setStatusMessage(null);
    try {
      const payload: Record<string, unknown> = {
        application_ids: selectedIds,
        to_stage: targetStage,
      };
      if (targetStage === "rejected" && rejectedReason) {
        payload.rejected_reason = t(`pipeline.reason.${rejectedReason}`);
      }
      const result = await api<BulkStageResponse>(`/jobs/${jobId}/applications/bulk-move`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      if (!mounted.current) return;
      invalidate();
      onClear();
      setRejectOpen(false);
      setReason("");
      const movedIds = result.succeeded.map((item) => item.application_id);
      const moved = movedIds.length;
      const failed = result.failed.length;
      setUndoableIds(movedIds);
      if (moved === 0) {
        setStatusMessage(t("bulk.noneMoved"));
      } else {
        const stageLabel = t(`stage.${targetStage}`);
        const msg =
          failed > 0
            ? t("bulk.movedPartial")
                .replace("{moved}", String(moved))
                .replace("{stage}", stageLabel)
                .replace("{failed}", String(failed))
            : t("bulk.moved").replace("{moved}", String(moved)).replace("{stage}", stageLabel);
        setStatusMessage(msg);
        toast(msg, {
          action: {
            label: t("pipeline.undo"),
            onClick: () => {
              void executeUndo(movedIds);
            },
          },
        });
      }
    } catch (err) {
      if (!mounted.current) return;
      setErrorMessage(err instanceof ApiError ? err.message : t("bulk.error"));
    } finally {
      busyRef.current = false;
      if (mounted.current) setBusy(false);
    }
  }

  if (selectedIds.length === 0 && !statusMessage && !errorMessage) return null;

  return (
    <div className="space-y-2">
      {selectedIds.length > 0 && (
        <div className="flex flex-wrap items-center gap-3 rounded-lg border bg-muted/60 p-3">
          <span className="text-sm font-medium">
            {t("bulk.selected").replace("{count}", String(selectedIds.length))}
          </span>
          <label className="flex items-center gap-2 text-sm">
            <span>{t("bulk.targetStage")}</span>
            <select
              aria-label={t("bulk.targetStage")}
              className="h-9 rounded-md border bg-background px-2.5 text-sm"
              value={targetStage}
              disabled={busy}
              onChange={(event) => setTargetStage(event.target.value as Stage)}
            >
              {stages.map((value) => (
                <option key={value} value={value}>
                  {t(`stage.${value}`)}
                </option>
              ))}
            </select>
          </label>
          <Button
            type="button"
            size="sm"
            disabled={busy}
            onClick={() => {
              if (targetStage === "rejected") {
                setReason("");
                setRejectOpen(true);
              } else {
                void executeMove();
              }
            }}
          >
            {busy ? t("common.processing") : t("bulk.apply")}
          </Button>
          <Button
            type="button"
            size="sm"
            variant="secondary"
            disabled={busy}
            onClick={() => setEmailOpen(true)}
          >
            {t("bulkEmail.open")}
          </Button>
          <Button type="button" size="sm" variant="outline" disabled={busy} onClick={onClear}>
            {t("bulk.clear")}
          </Button>
        </div>
      )}
      {statusMessage && (
        <div
          role="status"
          className="flex flex-wrap items-center justify-between gap-2 rounded-md border bg-card px-3 py-2 text-sm"
        >
          <span>{statusMessage}</span>
          {undoableIds.length > 0 && (
            <Button
              type="button"
              size="sm"
              variant="outline"
              disabled={busy}
              onClick={() => void executeUndo(undoableIds)}
            >
              {t("bulk.undo")}
            </Button>
          )}
        </div>
      )}
      {errorMessage && (
        <p role="alert" className="text-sm text-destructive">
          {errorMessage}
        </p>
      )}
      <Dialog
        open={rejectOpen}
        onOpenChange={(next) => {
          if (!busy) setRejectOpen(next);
        }}
      >
        <DialogContent closeDisabled={busy}>
          <DialogHeader>
            <DialogTitle>{t("bulk.rejectTitle")}</DialogTitle>
            <DialogDescription>
              {t("bulk.rejectHelp").replace("{count}", String(selectedIds.length))}
            </DialogDescription>
          </DialogHeader>
          <label className="block space-y-2 text-sm">
            <span className="font-medium">{t("pipeline.reason")}</span>
            <select
              aria-label={t("pipeline.reason")}
              className="h-10 w-full rounded-md border bg-background px-3"
              value={reason}
              disabled={busy}
              onChange={(event) => setReason(event.target.value as RejectionReason | "")}
            >
              <option value="">{t("pipeline.chooseReason")}</option>
              {rejectionReasons.map((item) => (
                <option key={item} value={item}>
                  {t(`pipeline.reason.${item}`)}
                </option>
              ))}
            </select>
          </label>
          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              disabled={busy}
              onClick={() => setRejectOpen(false)}
            >
              {t("common.cancel")}
            </Button>
            <Button
              type="button"
              variant="destructive"
              disabled={busy || !reason}
              onClick={() => {
                if (reason) void executeMove(reason);
              }}
            >
              {busy ? t("common.processing") : t("bulk.confirmReject")}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <BulkEmailDialog
        jobId={jobId}
        selectedIds={selectedIds}
        open={emailOpen}
        onOpenChange={setEmailOpen}
        onSent={({ queued, failed }) => {
          onClear();
          setUndoableIds([]);
          const msg =
            queued === 0
              ? t("bulkEmail.sentNone")
              : failed > 0
                ? t("bulkEmail.sentPartial")
                    .replace("{queued}", String(queued))
                    .replace("{failed}", String(failed))
                : t("bulkEmail.sentAll").replace("{count}", String(queued));
          setStatusMessage(msg);
          if (queued > 0) toast.success(msg);
          else toast.error(msg);
        }}
      />
    </div>
  );
}
