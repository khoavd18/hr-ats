"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useOptionalAuth } from "@/components/auth-provider";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { QueryFeedback } from "@/components/query-feedback";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { t } from "@/i18n/vi";
import { api } from "@/lib/api";
import type { JobStatus } from "@/lib/job-types";

type PublishChannel = "webhook" | "linkedin" | "facebook";
type PublicationStatus = "not_published" | "pending" | "published" | "unpublished" | "failed";

type PublicationItem = {
  channel: PublishChannel;
  status: PublicationStatus;
  action: "publish" | "unpublish";
  revision: number;
  synced_revision: number;
  external_id: string | null;
  external_url: string | null;
  last_error_code: string | null;
  requested_at: string | null;
  synced_at: string | null;
};

type PublicationList = {
  enabled: boolean;
  items: PublicationItem[];
};

type PendingAction = { channel: PublishChannel; action: "publish" | "unpublish" };

function isSafeHttpsUrl(value: string | null): value is string {
  if (!value) return false;
  try {
    const parsed = new URL(value);
    return parsed.protocol === "https:" && !parsed.username && !parsed.password;
  } catch {
    return false;
  }
}

export function JobPublicationsCard({ jobId, jobStatus }: { jobId: string; jobStatus: JobStatus }) {
  const auth = useOptionalAuth();
  const role = auth?.user?.role;
  const [open, setOpen] = useState(false);
  const [confirming, setConfirming] = useState<PendingAction | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const queryClient = useQueryClient();
  const queryKey = ["job-publications", jobId];
  const canManage = role === "admin" || role === "lead";

  const query = useQuery({
    queryKey,
    queryFn: ({ signal }) => api<PublicationList>(`/jobs/${jobId}/publications`, { signal }),
    enabled: canManage && open,
    retry: false,
  });

  const mutation = useMutation({
    mutationFn: ({ channel, action }: PendingAction) =>
      api<PublicationItem>(`/jobs/${jobId}/publications/${channel}/${action}`, { method: "POST" }),
    onSuccess: async () => {
      setNotice(t("publications.queued"));
      await queryClient.invalidateQueries({ queryKey });
    },
  });

  if (!canManage) return null;

  return (
    <section className="space-y-3 border-t pt-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold">{t("publications.title")}</h3>
        <Button
          type="button"
          size="sm"
          variant="outline"
          aria-expanded={open}
          onClick={() => {
            setNotice(null);
            setOpen((value) => !value);
          }}
        >
          {t(open ? "publications.close" : "publications.open")}
        </Button>
      </div>
      {open && (
        <div className="space-y-3">
          <p className="text-sm text-muted-foreground">{t("publications.description")}</p>
          <QueryFeedback
            pending={query.isPending}
            error={query.error}
            retry={() => {
              void query.refetch();
            }}
          />
          {query.data && !query.isError && (
            <>
              {!query.data.enabled && (
                <p role="status" className="rounded-md border bg-muted p-3 text-sm">
                  {t("publications.disabledNotice")}
                </p>
              )}
              {query.data.enabled && jobStatus !== "open" && (
                <p role="status" className="rounded-md border bg-muted p-3 text-sm">
                  {t("publications.mustBeOpen")}
                </p>
              )}
              <div className="grid gap-3 sm:grid-cols-3">
                {query.data.items.map((item) => {
                  const canPublish = query.data.enabled && jobStatus === "open";
                  const canUnpublish = query.data.enabled && item.revision > 0;
                  return (
                    <div key={item.channel} className="space-y-2 rounded-md border p-3">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium">
                          {t(`publications.channel.${item.channel}`)}
                        </span>
                        <Badge variant={item.status === "published" ? "default" : "secondary"}>
                          {t(`publications.status.${item.status}`)}
                        </Badge>
                      </div>
                      {item.status === "published" && isSafeHttpsUrl(item.external_url) && (
                        <a
                          href={item.external_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="block text-sm text-primary underline underline-offset-4"
                        >
                          {t("publications.viewPost")}
                        </a>
                      )}
                      {item.status === "failed" && (
                        <p className="text-xs text-destructive">{t("publications.syncFailed")}</p>
                      )}
                      <div className="flex flex-wrap gap-2 pt-1">
                        <Button
                          type="button"
                          size="sm"
                          disabled={!canPublish || mutation.isPending}
                          onClick={() =>
                            setConfirming({ channel: item.channel, action: "publish" })
                          }
                        >
                          {t(
                            item.status === "published" || item.status === "failed"
                              ? "publications.republish"
                              : "publications.publish",
                          )}
                        </Button>
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          disabled={!canUnpublish || mutation.isPending}
                          onClick={() =>
                            setConfirming({ channel: item.channel, action: "unpublish" })
                          }
                        >
                          {t("publications.unpublish")}
                        </Button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </>
          )}
          {notice && (
            <p role="status" className="text-sm">
              {notice}
            </p>
          )}
          {mutation.isError && (
            <p role="alert" className="text-sm text-destructive">
              {mutation.error.message}
            </p>
          )}
        </div>
      )}
      <ConfirmDialog
        open={confirming !== null}
        onOpenChange={(next) => {
          if (!next) setConfirming(null);
        }}
        title={t(
          confirming?.action === "unpublish"
            ? "publications.confirmUnpublishTitle"
            : "publications.confirmPublishTitle",
        )}
        description={
          confirming
            ? `${t(
                confirming.action === "unpublish"
                  ? "publications.confirmUnpublishDescription"
                  : "publications.confirmPublishDescription",
              )} ${t(`publications.channel.${confirming.channel}`)}.`
            : ""
        }
        confirmLabel={t(
          confirming?.action === "unpublish" ? "publications.unpublish" : "publications.publish",
        )}
        destructive={confirming?.action === "unpublish"}
        onConfirm={async () => {
          if (!confirming) return;
          await mutation.mutateAsync(confirming);
        }}
      />
    </section>
  );
}
