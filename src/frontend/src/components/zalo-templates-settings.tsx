"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PageHeader } from "@/components/page-header";
import { QueryFeedback } from "@/components/query-feedback";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { ZaloTemplate } from "@/components/zalo-compose";
import { t } from "@/i18n/vi";
import { api, ApiError } from "@/lib/api";

const PURPOSES = [
  "cv_received",
  "interview_invite",
  "interview_reminder",
  "offer_notice",
  "rejection_notice",
] as const;

type Purpose = (typeof PURPOSES)[number];

export function ZaloTemplatesSettings() {
  const queryClient = useQueryClient();
  const [templateId, setTemplateId] = useState("");
  const [name, setName] = useState("");
  const [purpose, setPurpose] = useState<Purpose>("interview_invite");
  const [paramKeys, setParamKeys] = useState("");
  const [created, setCreated] = useState(false);

  const query = useQuery({
    queryKey: ["zalo-templates"],
    queryFn: ({ signal }) => api<{ items: ZaloTemplate[] }>("/zalo/templates", { signal }),
  });

  const create = useMutation({
    mutationFn: () => {
      const keys = paramKeys
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean);
      return api<ZaloTemplate>("/zalo/templates", {
        method: "POST",
        body: JSON.stringify({
          template_id: templateId.trim(),
          name: name.trim(),
          purpose,
          param_keys: keys,
        }),
      });
    },
    onSuccess: async () => {
      setTemplateId("");
      setName("");
      setParamKeys("");
      setCreated(true);
      await queryClient.invalidateQueries({ queryKey: ["zalo-templates"] });
    },
  });

  const toggle = useMutation({
    mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) =>
      api<ZaloTemplate>(`/zalo/templates/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active }),
      }),
    onSuccess: async () => queryClient.invalidateQueries({ queryKey: ["zalo-templates"] }),
  });

  return (
    <div className="space-y-6">
      <PageHeader title={t("zaloTemplates.title")} description={t("zaloTemplates.description")} />
      <form
        className="grid gap-3 rounded-lg border bg-card p-4 sm:grid-cols-2"
        onSubmit={(event) => {
          event.preventDefault();
          setCreated(false);
          create.reset();
          toggle.reset();
          create.mutate();
        }}
      >
        <label className="space-y-1 text-sm">
          <span className="font-medium">{t("zaloTemplates.code")}</span>
          <Input
            required
            maxLength={64}
            value={templateId}
            onChange={(event) => setTemplateId(event.target.value)}
          />
        </label>
        <label className="space-y-1 text-sm">
          <span className="font-medium">{t("zaloTemplates.name")}</span>
          <Input
            required
            maxLength={200}
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </label>
        <label className="space-y-1 text-sm">
          <span className="font-medium">{t("zaloTemplates.purpose")}</span>
          <select
            className="h-10 w-full rounded-md border bg-background px-3"
            value={purpose}
            onChange={(event) => setPurpose(event.target.value as Purpose)}
          >
            {PURPOSES.map((item) => (
              <option key={item} value={item}>
                {t(`zaloTemplates.purpose.${item}`)}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-1 text-sm">
          <span className="font-medium">{t("zaloTemplates.paramKeys")}</span>
          <Input
            maxLength={1299}
            placeholder={t("zaloTemplates.paramKeysPlaceholder")}
            value={paramKeys}
            onChange={(event) => setParamKeys(event.target.value)}
          />
        </label>
        <div className="flex items-center gap-3 sm:col-span-2">
          <Button type="submit" disabled={create.isPending}>
            {t(create.isPending ? "common.processing" : "zaloTemplates.create")}
          </Button>
          {created && (
            <p role="status" className="text-sm">
              {t("zaloTemplates.created")}
            </p>
          )}
          {(create.error || toggle.error) && (
            <p role="alert" className="text-sm text-destructive">
              {(create.error ?? toggle.error) instanceof ApiError
                ? (create.error ?? toggle.error)?.message
                : t("api.unknown")}
            </p>
          )}
        </div>
      </form>
      <QueryFeedback
        pending={query.isPending}
        error={query.error}
        retry={() => {
          void query.refetch();
        }}
      />
      {query.data && !query.isError && (
        <div className="space-y-2">
          {query.data.items.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t("zaloTemplates.empty")}</p>
          ) : (
            query.data.items.map((item) => (
              <div
                key={item.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-lg border bg-card p-4 text-sm"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-medium">{item.name}</span>
                    <Badge variant={item.is_active ? "default" : "secondary"}>
                      {t(item.is_active ? "zaloTemplates.active" : "zaloTemplates.inactive")}
                    </Badge>
                  </div>
                  <p className="text-xs text-muted-foreground">
                    {`${item.template_id} · ${t(`zaloTemplates.purpose.${item.purpose}`)}`}
                  </p>
                  {item.param_keys.length > 0 && (
                    <p className="text-xs text-muted-foreground">{item.param_keys.join(", ")}</p>
                  )}
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={toggle.isPending}
                  onClick={() => {
                    create.reset();
                    toggle.reset();
                    toggle.mutate({ id: item.id, is_active: !item.is_active });
                  }}
                >
                  {t(item.is_active ? "zaloTemplates.deactivate" : "zaloTemplates.activate")}
                </Button>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
