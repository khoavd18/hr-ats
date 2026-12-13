"use client";

import { useEffect, useRef, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { t, type TranslationKey } from "@/i18n/vi";
import { api, ApiError } from "@/lib/api";
import type { ConnectionCheckResult, ConnectionTarget } from "@/lib/operations-types";

const targets: ConnectionTarget[] = ["smtp", "imap", "zalo"];

const codeLabels: Record<string, TranslationKey> = {
  SMTP_OK: "ops.connCode.SMTP_OK",
  SMTP_NOT_CONFIGURED: "ops.connCode.SMTP_NOT_CONFIGURED",
  SMTP_TLS_REQUIRED: "ops.connCode.SMTP_TLS_REQUIRED",
  SMTP_AUTH_FAILED: "ops.connCode.SMTP_AUTH_FAILED",
  SMTP_CONNECTION_FAILED: "ops.connCode.SMTP_CONNECTION_FAILED",
  IMAP_OK: "ops.connCode.IMAP_OK",
  IMAP_DISABLED: "ops.connCode.IMAP_DISABLED",
  IMAP_NOT_CONFIGURED: "ops.connCode.IMAP_NOT_CONFIGURED",
  IMAP_AUTH_FAILED: "ops.connCode.IMAP_AUTH_FAILED",
  IMAP_FOLDER_UNAVAILABLE: "ops.connCode.IMAP_FOLDER_UNAVAILABLE",
  IMAP_CONNECTION_FAILED: "ops.connCode.IMAP_CONNECTION_FAILED",
  ZALO_OK: "ops.connCode.ZALO_OK",
  ZALO_DISABLED: "ops.connCode.ZALO_DISABLED",
  ZALO_NOT_CONFIGURED: "ops.connCode.ZALO_NOT_CONFIGURED",
  ZALO_OAUTH_FAILED: "ops.connCode.ZALO_OAUTH_FAILED",
  ZALO_CONNECTION_FAILED: "ops.connCode.ZALO_CONNECTION_FAILED",
};

const authLabels: Record<string, TranslationKey> = {
  password: "ops.connAuth.password",
  google_oauth2: "ops.connAuth.google_oauth2",
  microsoft_oauth2: "ops.connAuth.microsoft_oauth2",
  zalo_oa_v4: "ops.connAuth.zalo_oa_v4",
  disabled: "ops.connAuth.disabled",
};

function describeCode(code: string): string {
  const key = codeLabels[code];
  return key ? t(key) : t("ops.connCode.UNKNOWN");
}

function describeAuth(authMode: string): string {
  const key = authLabels[authMode];
  return key ? t(key) : t("ops.connAuth.disabled");
}

export function ConnectionDiagnosticsCard() {
  const mounted = useRef(true);
  const [testing, setTesting] = useState<ConnectionTarget | null>(null);
  const [results, setResults] = useState<Partial<Record<ConnectionTarget, ConnectionCheckResult>>>(
    {},
  );
  const [errors, setErrors] = useState<Partial<Record<ConnectionTarget, string>>>({});

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  async function runCheck(target: ConnectionTarget) {
    if (testing !== null) return;
    setTesting(target);
    setErrors((prev) => ({ ...prev, [target]: undefined }));
    try {
      const res = await api<ConnectionCheckResult>(
        `/settings/operations/connections/${target}/test`,
        { method: "POST" },
      );
      if (!mounted.current) return;
      setResults((prev) => ({ ...prev, [target]: res }));
    } catch (err) {
      if (!mounted.current) return;
      setErrors((prev) => ({
        ...prev,
        [target]: err instanceof ApiError ? err.message : t("ops.connCode.UNKNOWN"),
      }));
    } finally {
      if (mounted.current) setTesting(null);
    }
  }

  return (
    <section className="space-y-3 rounded-lg border bg-card p-6">
      <div className="space-y-1">
        <h2 className="text-base font-semibold">{t("ops.connectionsTitle")}</h2>
        <p className="text-sm text-muted-foreground">{t("ops.connectionsHelp")}</p>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        {targets.map((target) => {
          const result = results[target];
          const error = errors[target];
          const isTesting = testing === target;
          return (
            <div key={target} className="space-y-3 rounded-md border p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-medium">{t(`ops.conn.${target}`)}</h3>
                {result && (
                  <Badge
                    variant={
                      result.status === "ok"
                        ? "default"
                        : result.status === "error"
                          ? "destructive"
                          : "secondary"
                    }
                  >
                    {t(`ops.connStatus.${result.status}`)}
                  </Badge>
                )}
              </div>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={testing !== null}
                onClick={() => void runCheck(target)}
              >
                {isTesting ? t("ops.connTesting") : t("ops.connTest")}
              </Button>
              {result && (
                <div role="status" className="space-y-1 text-xs text-muted-foreground">
                  <p className="text-foreground">{describeCode(result.code)}</p>
                  <p>{`${t("ops.connAuthLabel")}: ${describeAuth(result.auth_mode)}`}</p>
                  <p>{t("ops.connLatency").replace("{ms}", String(result.duration_ms))}</p>
                </div>
              )}
              {error && (
                <p role="alert" className="text-xs text-destructive">
                  {error}
                </p>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
