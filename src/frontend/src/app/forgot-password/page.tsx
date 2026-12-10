"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { t } from "@/i18n/vi";
import { api, ApiError } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [pending, setPending] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setPending(true);
    setError(null);
    try {
      await api("/auth/csrf");
      await api("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email: String(data.get("email")) }),
      });
      form.reset();
      setSubmitted(true);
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
          <h1 className="text-2xl font-semibold">{t("auth.forgotTitle")}</h1>
          <p className="text-sm text-muted-foreground">{t("auth.forgotDescription")}</p>
        </div>
        {submitted ? (
          <div className="space-y-4">
            <p role="status" className="rounded-md bg-secondary p-4 text-sm">
              {t("auth.forgotSent")}
            </p>
            <Button asChild className="w-full">
              <Link href="/login">{t("auth.backToLogin")}</Link>
            </Button>
          </div>
        ) : (
          <form onSubmit={submit} className="space-y-5">
            <div className="space-y-2">
              <label htmlFor="forgot-email">{t("auth.email")}</label>
              <Input
                id="forgot-email"
                name="email"
                type="email"
                autoComplete="email"
                required
                maxLength={254}
                disabled={pending}
              />
            </div>
            {error && (
              <p role="alert" className="text-sm text-destructive">
                {error}
              </p>
            )}
            <Button type="submit" className="w-full" disabled={pending}>
              {pending ? t("common.processing") : t("auth.forgotSubmit")}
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
