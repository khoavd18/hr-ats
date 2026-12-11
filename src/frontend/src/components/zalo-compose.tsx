"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { QueryFeedback } from "@/components/query-feedback";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { t, type TranslationKey } from "@/i18n/vi";
import { api, ApiError } from "@/lib/api";

export type ZaloTemplate = {
  id: string;
  template_id: string;
  name: string;
  purpose:
    "cv_received" | "interview_invite" | "interview_reminder" | "offer_notice" | "rejection_notice";
  param_keys: string[];
  is_active: boolean;
};

export type ZaloMessage = {
  id: string;
  application_id: string | null;
  template_id: string | null;
  template_code: string | null;
  template_name: string | null;
  to_phone: string | null;
  template_data: Record<string, string> | null;
  status: "draft" | "queued" | "sending" | "sent" | "failed" | "cancelled";
  external_message_id: string | null;
  error_code: string | null;
  confirmed_at: string | null;
  sent_at: string | null;
  created_at: string;
};

type MessageListResponse = { enabled: boolean; items: ZaloMessage[] };
type TemplateListResponse = { items: ZaloTemplate[] };

const failureKeys: Record<string, TranslationKey> = {
  ZALO_RATE_LIMITED: "zalo.failedRateLimited",
  INTEGRATION_DISABLED: "zalo.failedDisabled",
  ZALO_TEMPLATE_INACTIVE: "zalo.failedInactiveTemplate",
  PHONE_MISMATCH: "zalo.phoneMismatch",
  CONSENT_REQUIRED: "zalo.consentRequired",
};

function safeErrorMessage(error: unknown): string | null {
  if (!error) return null;
  return error instanceof ApiError ? error.message : t("api.unknown");
}

export function ZaloCompose({
  applicationId,
  phone,
  hasConsent,
}: {
  applicationId: string;
  phone: string | null;
  hasConsent: boolean;
}) {
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const [selectedTemplateId, setSelectedTemplateId] = useState("");
  const [values, setValues] = useState<Record<string, string>>({});
  const [confirmMessage, setConfirmMessage] = useState<ZaloMessage | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const normalizedDisplayPhone = (phone ?? "").trim();
  const messagesKey = ["zalo-messages", applicationId];
  const templates = useQuery({
    queryKey: ["zalo-templates"],
    queryFn: ({ signal }) => api<TemplateListResponse>("/zalo/templates", { signal }),
    enabled: open,
    retry: false,
    refetchOnWindowFocus: false,
  });
  const messages = useQuery({
    queryKey: messagesKey,
    queryFn: ({ signal }) =>
      api<MessageListResponse>(`/applications/${applicationId}/zalo-messages`, { signal }),
    enabled: open,
    retry: false,
    gcTime: 0,
    refetchOnWindowFocus: false,
    refetchInterval: (query) =>
      !query.state.error &&
      query.state.data?.items.some((item) => item.status === "queued" || item.status === "sending")
        ? 3000
        : false,
  });

  const activeTemplates = (templates.data?.items ?? []).filter((item) => item.is_active);
  const chosen =
    activeTemplates.find((item) => item.id === selectedTemplateId) ?? activeTemplates[0] ?? null;

  const saveDraft = useMutation({
    mutationFn: () => {
      if (!chosen) throw new Error(t("zalo.noTemplates"));
      const payloadData: Record<string, string> = {};
      for (const key of chosen.param_keys) {
        payloadData[key] = (values[key] ?? "").trim();
      }
      return api<ZaloMessage>(`/applications/${applicationId}/zalo-messages`, {
        method: "POST",
        body: JSON.stringify({
          template_id: chosen.id,
          to_phone: normalizedDisplayPhone || null,
          template_data: payloadData,
        }),
      });
    },
    onSuccess: async () => {
      setValues({});
      setNotice(t("zalo.draftSaved"));
      await queryClient.invalidateQueries({ queryKey: messagesKey });
    },
  });

  const sendMessage = useMutation({
    mutationFn: (messageId: string) =>
      api<ZaloMessage>(`/zalo/messages/${messageId}/send`, { method: "POST" }),
    onSuccess: async () => {
      setNotice(t("zalo.queued"));
      await queryClient.invalidateQueries({ queryKey: messagesKey });
    },
  });

  const cancelMessage = useMutation({
    mutationFn: (messageId: string) =>
      api<ZaloMessage>(`/zalo/messages/${messageId}/cancel`, { method: "POST" }),
    onSuccess: async () => {
      setNotice(t("zalo.cancelled"));
      await queryClient.invalidateQueries({ queryKey: messagesKey });
    },
  });

  function clearFeedback() {
    setNotice(null);
    saveDraft.reset();
    sendMessage.reset();
    cancelMessage.reset();
  }

  const errorMessage = safeErrorMessage(
    saveDraft.error ?? sendMessage.error ?? cancelMessage.error,
  );
  const canConfirmData =
    confirmMessage?.template_data && Object.keys(confirmMessage.template_data).length > 0
      ? Object.entries(confirmMessage.template_data)
          .map(([k, v]) => `${k}: ${v}`)
          .join(" · ")
      : "";

  return (
    <section aria-label={t("zalo.title")} className="space-y-3 border-t pt-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="font-semibold">{t("zalo.title")}</h2>
        <Button
          type="button"
          size="sm"
          variant="outline"
          aria-expanded={open}
          onClick={() => {
            clearFeedback();
            setOpen((prev) => !prev);
          }}
        >
          {t(open ? "zalo.close" : "zalo.open")}
        </Button>
      </div>
      {open && (
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">{t("zalo.description")}</p>
          <QueryFeedback
            pending={messages.isPending || templates.isPending}
            error={messages.error ?? templates.error}
            retry={() => {
              void messages.refetch();
              void templates.refetch();
            }}
          />
          {messages.data && !messages.isError && (
            <>
              {!messages.data.enabled && (
                <p role="status" className="rounded-md border bg-muted p-3 text-sm">
                  {t("zalo.disabledNotice")}
                </p>
              )}
              {!hasConsent ? (
                <p role="status" className="rounded-md border bg-muted p-3 text-sm">
                  {t("zalo.noConsent")}
                </p>
              ) : !normalizedDisplayPhone ? (
                <p role="status" className="rounded-md border bg-muted p-3 text-sm">
                  {t("zalo.noPhone")}
                </p>
              ) : templates.data && !templates.isError ? (
                activeTemplates.length === 0 ? (
                  <p className="text-sm text-muted-foreground">{t("zalo.noTemplates")}</p>
                ) : (
                  <form
                    className="space-y-3 rounded-md border p-3"
                    onSubmit={(event) => {
                      event.preventDefault();
                      clearFeedback();
                      saveDraft.mutate();
                    }}
                  >
                    <label className="block space-y-1 text-sm">
                      <span className="font-medium">{t("zalo.template")}</span>
                      <select
                        className="h-10 w-full rounded-md border bg-background px-3"
                        value={chosen?.id ?? ""}
                        onChange={(event) => {
                          setSelectedTemplateId(event.target.value);
                          setValues({});
                        }}
                      >
                        {activeTemplates.map((tpl) => (
                          <option key={tpl.id} value={tpl.id}>
                            {`${tpl.name} (${tpl.template_id})`}
                          </option>
                        ))}
                      </select>
                    </label>
                    <div className="space-y-1 text-sm">
                      <p className="font-medium">{t("zalo.phone")}</p>
                      <p className="rounded-md border bg-muted/50 px-3 py-2 font-medium">
                        {normalizedDisplayPhone}
                      </p>
                      <p className="text-xs text-muted-foreground">{t("zalo.phoneHint")}</p>
                    </div>
                    {chosen && chosen.param_keys.length > 0 && (
                      <div className="space-y-2">
                        <p className="text-sm font-medium">{t("zalo.params")}</p>
                        {chosen.param_keys.map((key) => (
                          <label key={key} className="block space-y-1 text-sm">
                            <span className="text-muted-foreground">{key}</span>
                            <Input
                              required
                              maxLength={200}
                              value={values[key] ?? ""}
                              onChange={(event) =>
                                setValues((prev) => ({ ...prev, [key]: event.target.value }))
                              }
                            />
                          </label>
                        ))}
                      </div>
                    )}
                    <Button type="submit" size="sm" disabled={saveDraft.isPending}>
                      {t(saveDraft.isPending ? "common.processing" : "zalo.saveDraft")}
                    </Button>
                  </form>
                )
              ) : null}
              {notice && (
                <p role="status" className="text-sm">
                  {notice}
                </p>
              )}
              {errorMessage && (
                <p role="alert" className="text-sm text-destructive">
                  {errorMessage}
                </p>
              )}
              <div className="space-y-2">
                <h3 className="text-sm font-semibold">{t("zalo.history")}</h3>
                {messages.data.items.length === 0 ? (
                  <p className="text-sm text-muted-foreground">{t("zalo.empty")}</p>
                ) : (
                  <ul className="space-y-2">
                    {messages.data.items.map((item) => (
                      <li key={item.id} className="space-y-2 rounded-md border p-3 text-sm">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-medium">
                            {item.template_name ?? item.template_code ?? t("zalo.title")}
                          </span>
                          <Badge variant={item.status === "sent" ? "default" : "secondary"}>
                            {t(`zalo.status.${item.status}`)}
                          </Badge>
                        </div>
                        {item.to_phone && (
                          <p className="text-xs text-muted-foreground">
                            {`${t("zalo.recipientLabel")}: ${item.to_phone}`}
                          </p>
                        )}
                        {item.template_data && Object.keys(item.template_data).length > 0 && (
                          <dl className="grid gap-1 rounded bg-muted/50 p-2 text-xs">
                            {Object.entries(item.template_data).map(([k, v]) => (
                              <div key={k} className="flex gap-2">
                                <dt className="font-medium">{`${k}:`}</dt>
                                <dd className="break-words">{v}</dd>
                              </div>
                            ))}
                          </dl>
                        )}
                        {item.status === "failed" && (
                          <p className="text-xs text-destructive">
                            {t(
                              (item.error_code && failureKeys[item.error_code]) ||
                                "zalo.failedHint",
                            )}
                          </p>
                        )}
                        <div className="flex flex-wrap gap-2">
                          {(item.status === "draft" || item.status === "failed") && (
                            <Button
                              type="button"
                              size="sm"
                              disabled={!messages.data.enabled || sendMessage.isPending}
                              onClick={() => {
                                clearFeedback();
                                setConfirmMessage(item);
                              }}
                            >
                              {t(item.status === "failed" ? "zalo.resend" : "zalo.sendTrigger")}
                            </Button>
                          )}
                          {(item.status === "draft" || item.status === "queued") && (
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              disabled={cancelMessage.isPending}
                              onClick={() => {
                                clearFeedback();
                                cancelMessage.mutate(item.id);
                              }}
                            >
                              {t("zalo.cancel")}
                            </Button>
                          )}
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </>
          )}
        </div>
      )}
      <ConfirmDialog
        open={confirmMessage !== null}
        onOpenChange={(next) => {
          if (!next) setConfirmMessage(null);
        }}
        title={t("zalo.confirmTitle")}
        description={
          confirmMessage
            ? [
                t("zalo.confirmDescription"),
                `${confirmMessage.template_name ?? confirmMessage.template_code ?? ""}${
                  confirmMessage.to_phone ? ` (${confirmMessage.to_phone})` : ""
                }`,
                canConfirmData,
              ]
                .filter(Boolean)
                .join(" — ")
            : ""
        }
        confirmLabel={t("zalo.send")}
        onConfirm={async () => {
          if (!confirmMessage) return;
          await sendMessage.mutateAsync(confirmMessage.id);
        }}
      />
    </section>
  );
}
