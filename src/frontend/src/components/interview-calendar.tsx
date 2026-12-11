"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { t } from "@/i18n/vi";
import { api } from "@/lib/api";

export type CalendarStatus = {
  status: "disabled" | "not_synced" | "pending" | "synced" | "failed";
  meeting_url: string | null;
  revision: number;
};

export function InterviewCalendar({ id, revision }: { id: string; revision: number }) {
  const client = useQueryClient();
  const queryKey = ["interview-calendar", id, revision];
  const path = `/interviews/${id}/calendar`;
  const query = useQuery({
    queryKey,
    queryFn: ({ signal }) => api<CalendarStatus>(path, { signal }),
    refetchInterval: 5000,
  });
  const action = useMutation({
    mutationFn: () => api<CalendarStatus>(`${path}/retry`, { method: "POST" }),
    onSuccess: (data) => client.setQueryData(queryKey, data),
  });
  const data = query.data;
  return (
    <section aria-label={t("calendar.title")} className="space-y-2 rounded-md bg-muted p-3 text-sm">
      <h4 className="font-medium">{t("calendar.title")}</h4>
      {query.isPending && <p role="status">{t("common.loading")}</p>}
      {query.isError && (
        <Button type="button" size="sm" variant="outline" onClick={() => void query.refetch()}>
          {t("common.retry")}
        </Button>
      )}
      {data && !query.isError && (
        <>
          <p role="status">{t(`calendar.status.${data.status}`)}</p>
          {data.meeting_url &&
            /^https:\/\/meet\.google\.com\/[a-z]{3}-[a-z]{4}-[a-z]{3}$/.test(data.meeting_url) && (
              <a
                className="inline-block underline"
                href={data.meeting_url}
                target="_blank"
                rel="noopener noreferrer"
              >
                {t("calendar.openMeet")}
              </a>
            )}
          {data.status !== "disabled" && (
            <Button
              type="button"
              size="sm"
              variant="outline"
              className="ml-2"
              disabled={action.isPending || data.status === "pending"}
              onClick={() => action.mutate()}
            >
              {t(action.isPending ? "common.processing" : "calendar.retry")}
            </Button>
          )}
        </>
      )}
      {action.isError && (
        <p role="alert" className="text-destructive">
          {action.error.message}
        </p>
      )}
    </section>
  );
}
