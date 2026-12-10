import { reportDate, shiftDay } from "@/lib/report-types";

export type ReportDraftKind = "daily" | "weekly";
export type ReportDraftStatus = "pending" | "generating" | "ready" | "failed" | "approved";
export type ReportDeliveryStatus = "queued" | "sending" | "sent" | "failed" | "uncertain";

export type ReportDraft = {
  id: string;
  kind: ReportDraftKind;
  from_date: string;
  to_date: string;
  as_of: string;
  snapshot: Record<
    "new_cvs" | "screened" | "submitted" | "interviews" | "offers" | "placements" | "overdue_jobs",
    number
  >;
  definition_status: "draft";
  status: ReportDraftStatus;
  revision: number;
  text: string | null;
  ai_text: string | null;
  ai_model?: string | null;
  ai_prompt_version?: string | null;
  approved_by?: string | null;
  approved_at?: string | null;
  approved_revision?: number | null;
  deliveries: {
    id: string;
    channel: "email" | "telegram";
    recipient_id?: string | null;
    recipient_name?: string | null;
    status: ReportDeliveryStatus;
    sent_at?: string | null;
    error_code?: string | null;
  }[];
  created_at: string;
};

export type ReportDraftList = { items: ReportDraft[]; total: number };
export type ReportDraftOptions = {
  email_recipients: { id: string; full_name: string; email: string }[];
  telegram_enabled: boolean;
};

/** API period boundaries are Vietnam calendar dates; the upper bound is exclusive. */
export function reportDraftPeriod(report: Pick<ReportDraft, "from_date" | "to_date">): string {
  const from = reportDate(report.from_date);
  const through = reportDate(shiftDay(report.to_date, -1));
  return from === through ? from : `${from} – ${through}`;
}

export function reportDraftPending(report: ReportDraft): boolean {
  return (
    report.status === "pending" ||
    report.status === "generating" ||
    report.deliveries.some((delivery) => ["queued", "sending"].includes(delivery.status))
  );
}
