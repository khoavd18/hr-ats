"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { t } from "@/i18n/vi";
import { api, ApiError } from "@/lib/api";

export default function ResetPasswordPage() {
  const [token, setToken] = useState<string>("");
  const [tokenChecked, setTokenChecked] = useState(false);
  const [pending, setPending] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const hashParams = new URLSearchParams(window.location.hash.replace(/^#/, ""));
    const incoming = hashParams.get("token")?.trim() ?? "";
    if (incoming) {
      setToken(incoming);
      // Remove the one-time fragment token from the browser address bar immediately.
      window.history.replaceState({}, "", "/reset-password");
    }
    setTokenChecked(true);
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) {
      setError(t("auth.resetMissingToken"));
      return;
    }
    const form = event.currentTarget;
    const data = new FormData(form);
    const nextPassword = String(data.get("new_password"));
    const confirmPassword = String(data.get("confirm_password"));
    if (nextPassword !== confirmPassword) {
      setError(t("auth.passwordMismatch"));
      return;
    }
    setPending(true);
    setError(null);
    try {
      await api("/auth/csrf");
      await api("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token, new_password: nextPassword }),
      });
      form.reset();
      setToken("");
      setDone(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("api.unknown"));
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-secondary p-8">
      <section className="w-full max-w-md space-y-6 rounded-xl border bg-card p-8 shadow-sm">
        <div className="space-y-2">
          <p className="text-sm font-medium text-primary">{t("app.name")}</p>
          <h1 className="text-2xl font-semibold">{t("auth.resetTitle")}</h1>
          <p className="text-sm text-muted-foreground">{t("auth.resetDescription")}</p>
        </div>
        {done ? (
          <div className="space-y-4">
            <p role="status" className="rounded-md bg-secondary p-4 text-sm">
              {t("auth.resetSuccess")}
            </p>
            <Button asChild className="w-full">
              <Link href="/login">{t("auth.backToLogin")}</Link>
            </Button>
          </div>
        ) : tokenChecked && !token ? (
          <div className="space-y-4">
            <p role="alert" className="text-sm text-destructive">
              {t("auth.resetMissingToken")}
            </p>
            <div className="flex flex-col gap-2">
              <Button asChild className="w-full">
                <Link href="/forgot-password">{t("auth.forgotTitle")}</Link>
              </Button>
              <Button asChild variant="outline" className="w-full">
                <Link href="/login">{t("auth.backToLogin")}</Link>
              </Button>
            </div>
          </div>
        ) : (
          <form onSubmit={submit} className="space-y-5">
            <div className="space-y-2">
              <label htmlFor="reset-password">{t("auth.newPassword")}</label>
              <Input
                id="reset-password"
                name="new_password"
                type="password"
                autoComplete="new-password"
                required
                minLength={12}
                maxLength={128}
                disabled={pending}
                aria-describedby="reset-password-hint"
              />
              <p id="reset-password-hint" className="text-sm text-muted-foreground">
                {t("auth.passwordHint")}
              </p>
            </div>
            <div className="space-y-2">
              <label htmlFor="reset-confirm">{t("auth.confirmPassword")}</label>
              <Input
                id="reset-confirm"
                name="confirm_password"
                type="password"
                autoComplete="new-password"
                required
                minLength={12}
                maxLength={128}
                disabled={pending}
              />
            </div>
            {error && (
              <p role="alert" className="text-sm text-destructive">
                {error}
              </p>
            )}
            <Button type="submit" className="w-full" disabled={pending}>
              {pending ? t("common.processing") : t("auth.resetSubmit")}
            </Button>
            <div className="text-center">
              <Link href="/login" className="text-sm text-muted-foreground hover:underline">
                {t("auth.backToLogin")}
              </Link>
            </div>
          </form>
        )}
      </section>
    </main>
  );
}
