"use client";

import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { PageHeader } from "@/components/page-header";
import { useAuth } from "@/components/auth-provider";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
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
import type { UserSession } from "@/lib/auth-types";

const dateTimeFormat = new Intl.DateTimeFormat("vi-VN", {
  dateStyle: "short",
  timeStyle: "short",
  timeZone: "Asia/Ho_Chi_Minh",
});

function formatTimestamp(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : dateTimeFormat.format(date);
}

export function AccountSecurity() {
  const { user, reload } = useAuth();
  const queryClient = useQueryClient();
  const [pwPending, setPwPending] = useState(false);
  const [pwError, setPwError] = useState<string | null>(null);
  const [revokingId, setRevokingId] = useState<string | null>(null);
  const [confirmMode, setConfirmMode] = useState<"others" | "all" | null>(null);

  const sessions = useQuery({
    queryKey: ["auth-sessions"],
    queryFn: ({ signal }) => api<{ items: UserSession[] }>("/auth/sessions", { signal }),
    enabled: user !== null,
    retry: false,
  });

  async function submitPassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const currentPassword = String(data.get("current_password"));
    const newPassword = String(data.get("new_password"));
    const confirmPassword = String(data.get("confirm_password"));
    if (newPassword !== confirmPassword) {
      setPwError(t("auth.passwordMismatch"));
      return;
    }
    setPwPending(true);
    setPwError(null);
    try {
      await api("/auth/change-password", {
        method: "POST",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });
      form.reset();
      toast.success(t("account.passwordChanged"));
      queryClient.clear();
      await reload();
    } catch (err) {
      setPwError(err instanceof ApiError ? err.message : t("api.unknown"));
    } finally {
      setPwPending(false);
    }
  }

  async function revokeSingle(sessionId: string) {
    setRevokingId(sessionId);
    try {
      await api(`/auth/sessions/${sessionId}`, { method: "DELETE" });
      toast.success(t("account.sessionRevoked"));
      await queryClient.invalidateQueries({ queryKey: ["auth-sessions"] });
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t("api.unknown"));
    } finally {
      setRevokingId(null);
    }
  }

  async function confirmBulkAction() {
    if (confirmMode === "others") {
      await api("/auth/sessions/revoke-others", { method: "POST" });
      toast.success(t("account.othersRevoked"));
      await queryClient.invalidateQueries({ queryKey: ["auth-sessions"] });
      return;
    }
    if (confirmMode === "all") {
      await api("/auth/logout-all", { method: "POST" });
      queryClient.clear();
      await reload();
    }
  }

  if (!user) return null;
  const sessionList = sessions.data?.items ?? [];
  const hasOtherSessions = sessionList.some((item) => !item.is_current);

  return (
    <div className="space-y-8">
      <PageHeader title={t("account.title")} description={t("account.description")} />

      <section className="rounded-lg border bg-card p-6">
        <div className="mb-5 space-y-1">
          <h2 className="text-lg font-semibold">{t("account.changePasswordTitle")}</h2>
          <p className="text-sm text-muted-foreground">{t("account.changePasswordDescription")}</p>
        </div>
        <form onSubmit={submitPassword} className="max-w-md space-y-4">
          <div className="space-y-2">
            <label htmlFor="current_password">{t("account.currentPassword")}</label>
            <Input
              id="current_password"
              name="current_password"
              type="password"
              autoComplete="current-password"
              required
              maxLength={128}
              disabled={pwPending}
            />
          </div>
          <div className="space-y-2">
            <label htmlFor="account_new_password">{t("auth.newPassword")}</label>
            <Input
              id="account_new_password"
              name="new_password"
              type="password"
              autoComplete="new-password"
              required
              minLength={12}
              maxLength={128}
              disabled={pwPending}
              aria-describedby="account-password-hint"
            />
            <p id="account-password-hint" className="text-sm text-muted-foreground">
              {t("users.passwordHint")}
            </p>
          </div>
          <div className="space-y-2">
            <label htmlFor="account_confirm_password">{t("auth.confirmPassword")}</label>
            <Input
              id="account_confirm_password"
              name="confirm_password"
              type="password"
              autoComplete="new-password"
              required
              minLength={12}
              maxLength={128}
              disabled={pwPending}
            />
          </div>
          {pwError && (
            <p role="alert" className="text-sm text-destructive">
              {pwError}
            </p>
          )}
          <Button type="submit" disabled={pwPending}>
            {pwPending ? t("common.processing") : t("account.changePasswordSubmit")}
          </Button>
        </form>
      </section>

      <section className="space-y-4 rounded-lg border bg-card p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <h2 className="text-lg font-semibold">{t("account.sessionsTitle")}</h2>
            <p className="text-sm text-muted-foreground">{t("account.sessionsDescription")}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={!hasOtherSessions}
              onClick={() => setConfirmMode("others")}
            >
              {t("account.revokeOthers")}
            </Button>
            <Button
              variant="destructive"
              size="sm"
              disabled={sessionList.length === 0}
              onClick={() => setConfirmMode("all")}
            >
              {t("account.logoutAll")}
            </Button>
          </div>
        </div>

        {sessions.isPending && <p role="status">{t("common.loading")}</p>}
        {sessions.isError && (
          <div className="space-y-3">
            <p role="alert">
              {sessions.error instanceof ApiError ? sessions.error.message : t("api.unknown")}
            </p>
            <Button variant="outline" onClick={() => void sessions.refetch()}>
              {t("common.retry")}
            </Button>
          </div>
        )}
        {sessions.data && (
          <div className="rounded-lg border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>{t("account.device")}</TableHead>
                  <TableHead>{t("account.ipAddress")}</TableHead>
                  <TableHead>{t("account.signedInAt")}</TableHead>
                  <TableHead>{t("account.lastSeen")}</TableHead>
                  <TableHead>{t("users.actions")}</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {sessionList.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={5}>{t("account.sessionsEmpty")}</TableCell>
                  </TableRow>
                )}
                {sessionList.map((item) => (
                  <TableRow key={item.id}>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <span>{item.device_label}</span>
                        {item.is_current && (
                          <Badge variant="secondary">{t("account.currentDevice")}</Badge>
                        )}
                      </div>
                    </TableCell>
                    <TableCell>{item.ip_address ?? t("account.unknownIp")}</TableCell>
                    <TableCell>{formatTimestamp(item.created_at)}</TableCell>
                    <TableCell>{formatTimestamp(item.last_seen_at)}</TableCell>
                    <TableCell>
                      {!item.is_current && (
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={revokingId === item.id}
                          onClick={() => void revokeSingle(item.id)}
                        >
                          {revokingId === item.id
                            ? t("common.processing")
                            : t("account.revokeSession")}
                        </Button>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </section>

      <ConfirmDialog
        open={confirmMode !== null}
        onOpenChange={(open) => {
          if (!open) setConfirmMode(null);
        }}
        title={confirmMode === "all" ? t("account.logoutAllTitle") : t("account.revokeOthersTitle")}
        description={
          confirmMode === "all"
            ? t("account.logoutAllDescription")
            : t("account.revokeOthersDescription")
        }
        destructive={confirmMode === "all"}
        onConfirm={confirmBulkAction}
      />
    </div>
  );
}
