"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { t } from "@/i18n/vi";
import { api, ApiError } from "@/lib/api";

type Recommendation = "strong_yes" | "yes" | "neutral" | "no" | "strong_no";

type CriterionRow = {
  criterion: string;
  score: number;
  note: string | null;
};

type ScorecardItem = {
  id: string;
  interview_id: string;
  reviewer_id: string;
  reviewer_name: string;
  recommendation: Recommendation;
  overall_score: number;
  criteria_scores: CriterionRow[];
  strengths: string | null;
  concerns: string | null;
  is_mine: boolean;
  created_at: string;
  updated_at: string;
};

type ScorecardListResponse = {
  items: ScorecardItem[];
  average_score: number | null;
  total: number;
};

const recommendations: readonly Recommendation[] = [
  "strong_yes",
  "yes",
  "neutral",
  "no",
  "strong_no",
];
const scoreOptions = [1, 2, 3, 4, 5] as const;

function starterCriteria(): CriterionRow[] {
  return [
    { criterion: t("scorecard.default.technical"), score: 3, note: null },
    { criterion: t("scorecard.default.experience"), score: 3, note: null },
    { criterion: t("scorecard.default.communication"), score: 3, note: null },
    { criterion: t("scorecard.default.culture"), score: 3, note: null },
  ];
}

export function InterviewScorecard({ interviewId, round }: { interviewId: string; round: number }) {
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const [recommendation, setRecommendation] = useState<Recommendation>("neutral");
  const [overallScore, setOverallScore] = useState<number>(3);
  const [criteria, setCriteria] = useState<CriterionRow[]>(starterCriteria);
  const [strengths, setStrengths] = useState("");
  const [concerns, setConcerns] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hydratedId, setHydratedId] = useState<string | null>(null);
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    setRecommendation("neutral");
    setOverallScore(3);
    setCriteria(starterCriteria());
    setStrengths("");
    setConcerns("");
    setError(null);
    setHydratedId(null);
    setDirty(false);
  }, [interviewId]);

  const list = useQuery({
    queryKey: ["interview-scorecards", interviewId],
    queryFn: ({ signal }) =>
      api<ScorecardListResponse>(`/interviews/${interviewId}/scorecards`, { signal }),
    enabled: open,
    retry: false,
  });

  useEffect(() => {
    if (dirty) return;
    const mine = list.data?.items.find((item) => item.is_mine);
    if (mine && hydratedId !== mine.updated_at) {
      setRecommendation(mine.recommendation);
      setOverallScore(mine.overall_score);
      setCriteria(mine.criteria_scores.length > 0 ? mine.criteria_scores : starterCriteria());
      setStrengths(mine.strengths ?? "");
      setConcerns(mine.concerns ?? "");
      setHydratedId(mine.updated_at);
    }
  }, [list.data, hydratedId, dirty]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const cleaned = criteria
      .map((row) => ({
        criterion: row.criterion.trim(),
        score: row.score,
        note: row.note?.trim() || null,
      }))
      .filter((row) => row.criterion.length > 0);
    if (cleaned.length === 0) {
      setError(t("scorecard.criteriaRequired"));
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await api(`/interviews/${interviewId}/scorecards/me`, {
        method: "PUT",
        body: JSON.stringify({
          recommendation,
          overall_score: overallScore,
          criteria_scores: cleaned,
          strengths: strengths.trim() || null,
          concerns: concerns.trim() || null,
        }),
      });
      setDirty(false);
      toast.success(t("scorecard.saved"));
      await queryClient.invalidateQueries({ queryKey: ["interview-scorecards", interviewId] });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("api.unknown"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="border-t pt-3">
      <Button
        type="button"
        size="sm"
        variant="outline"
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
      >
        {t(open ? "scorecard.toggleClose" : "scorecard.toggleOpen")}
      </Button>
      {open && (
        <div className="mt-3 space-y-4 rounded-md bg-secondary/40 p-4">
          {list.isPending && <p role="status">{t("common.loading")}</p>}
          {list.isError && (
            <div className="space-y-2">
              <p role="alert" className="text-sm text-destructive">
                {list.error instanceof ApiError ? list.error.message : t("api.unknown")}
              </p>
              <Button size="sm" variant="outline" onClick={() => void list.refetch()}>
                {t("common.retry")}
              </Button>
            </div>
          )}
          {list.data && (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center gap-2 text-sm">
                <Badge variant="secondary">{`${t("scorecard.count")}: ${list.data.total}`}</Badge>
                {list.data.average_score !== null && (
                  <Badge variant="outline">
                    {`${t("scorecard.average")}: ${list.data.average_score}/5`}
                  </Badge>
                )}
              </div>
              {list.data.items.length === 0 ? (
                <p className="text-sm text-muted-foreground">{t("scorecard.empty")}</p>
              ) : (
                <ul className="space-y-2">
                  {list.data.items.map((item) => (
                    <li key={item.id} className="space-y-2 rounded-md border bg-card p-3 text-sm">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="font-medium">{item.reviewer_name}</span>
                          {item.is_mine && (
                            <Badge variant="secondary">{t("scorecard.mineBadge")}</Badge>
                          )}
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge variant="outline">{`${item.overall_score}/5`}</Badge>
                          <span>{t(`scorecard.rec.${item.recommendation}`)}</span>
                        </div>
                      </div>
                      <ul className="space-y-1 text-xs text-muted-foreground">
                        {item.criteria_scores.map((c, idx) => (
                          <li key={`${item.id}-${idx}`}>
                            {c.note
                              ? `${c.criterion}: ${c.score}/5 — ${c.note}`
                              : `${c.criterion}: ${c.score}/5`}
                          </li>
                        ))}
                      </ul>
                      {item.strengths && (
                        <p className="whitespace-pre-wrap text-xs">
                          {`${t("scorecard.strengths")}: ${item.strengths}`}
                        </p>
                      )}
                      {item.concerns && (
                        <p className="whitespace-pre-wrap text-xs">
                          {`${t("scorecard.concerns")}: ${item.concerns}`}
                        </p>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {list.isSuccess && list.data && !list.isError && (
            <form
              aria-label={`${t("scorecard.myTitle")} ${round}`}
              className="space-y-3 border-t pt-3"
              onSubmit={submit}
            >
              <h4 className="text-sm font-semibold">{t("scorecard.myTitle")}</h4>
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="block space-y-1 text-sm">
                  <span>{t("scorecard.recommendation")}</span>
                  <select
                    className="h-10 w-full rounded-md border bg-background px-2 text-sm"
                    value={recommendation}
                    disabled={saving}
                    onChange={(e) => {
                      setDirty(true);
                      setRecommendation(e.target.value as Recommendation);
                    }}
                  >
                    {recommendations.map((rec) => (
                      <option key={rec} value={rec}>
                        {t(`scorecard.rec.${rec}`)}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="block space-y-1 text-sm">
                  <span>{t("scorecard.overall")}</span>
                  <select
                    className="h-10 w-full rounded-md border bg-background px-2 text-sm"
                    value={overallScore}
                    disabled={saving}
                    onChange={(e) => {
                      setDirty(true);
                      setOverallScore(Number(e.target.value));
                    }}
                  >
                    {scoreOptions.map((val) => (
                      <option key={val} value={val}>
                        {`${val}/5`}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">{t("scorecard.criteria")}</span>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={saving || criteria.length >= 20}
                    onClick={() => {
                      setDirty(true);
                      setCriteria((prev) => [...prev, { criterion: "", score: 3, note: null }]);
                    }}
                  >
                    {t("scorecard.addCriterion")}
                  </Button>
                </div>
                {criteria.map((row, index) => (
                  <div key={index} className="grid gap-2 sm:grid-cols-[1fr_84px_1fr_auto]">
                    <Input
                      aria-label={`${t("scorecard.criterionName")} ${index + 1}`}
                      value={row.criterion}
                      maxLength={200}
                      disabled={saving}
                      required
                      onChange={(e) => {
                        setDirty(true);
                        setCriteria((prev) =>
                          prev.map((item, i) =>
                            i === index ? { ...item, criterion: e.target.value } : item,
                          ),
                        );
                      }}
                    />
                    <select
                      aria-label={`${t("scorecard.criterionScore")} ${index + 1}`}
                      className="h-10 rounded-md border bg-background px-2 text-sm"
                      value={row.score}
                      disabled={saving}
                      onChange={(e) => {
                        setDirty(true);
                        setCriteria((prev) =>
                          prev.map((item, i) =>
                            i === index ? { ...item, score: Number(e.target.value) } : item,
                          ),
                        );
                      }}
                    >
                      {scoreOptions.map((val) => (
                        <option key={val} value={val}>
                          {`${val}/5`}
                        </option>
                      ))}
                    </select>
                    <Input
                      aria-label={`${t("scorecard.criterionNote")} ${index + 1}`}
                      placeholder={t("scorecard.criterionNote")}
                      value={row.note ?? ""}
                      maxLength={1000}
                      disabled={saving}
                      onChange={(e) => {
                        setDirty(true);
                        setCriteria((prev) =>
                          prev.map((item, i) =>
                            i === index ? { ...item, note: e.target.value || null } : item,
                          ),
                        );
                      }}
                    />
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={saving || criteria.length <= 1}
                      onClick={() => {
                        setDirty(true);
                        setCriteria((prev) => prev.filter((_, i) => i !== index));
                      }}
                    >
                      {t("scorecard.removeCriterion")}
                    </Button>
                  </div>
                ))}
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <label className="block space-y-1 text-sm">
                  <span>{t("scorecard.strengths")}</span>
                  <textarea
                    className="min-h-16 w-full rounded-md border bg-background p-2 text-sm"
                    maxLength={10000}
                    disabled={saving}
                    value={strengths}
                    onChange={(e) => {
                      setDirty(true);
                      setStrengths(e.target.value);
                    }}
                  />
                </label>
                <label className="block space-y-1 text-sm">
                  <span>{t("scorecard.concerns")}</span>
                  <textarea
                    className="min-h-16 w-full rounded-md border bg-background p-2 text-sm"
                    maxLength={10000}
                    disabled={saving}
                    value={concerns}
                    onChange={(e) => {
                      setDirty(true);
                      setConcerns(e.target.value);
                    }}
                  />
                </label>
              </div>

              {error && (
                <p role="alert" className="text-sm text-destructive">
                  {error}
                </p>
              )}
              <Button type="submit" size="sm" disabled={saving}>
                {t(saving ? "common.processing" : "scorecard.save")}
              </Button>
            </form>
          )}
        </div>
      )}
    </div>
  );
}
