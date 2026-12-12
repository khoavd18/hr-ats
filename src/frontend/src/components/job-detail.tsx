"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { PageHeader } from "@/components/page-header";
import { QueryFeedback } from "@/components/query-feedback";
import { AiLevelBadge } from "@/components/ai-level-badge";
import { AiCounts } from "@/components/ai-counts";
import { BulkStageBar } from "@/components/bulk-stage-bar";
import { CvUpload } from "@/components/cv-upload";
import { JobPublicationsCard } from "@/components/job-publications-card";
import { CandidateProfile } from "@/components/candidate-profile";
import { AddFromBank } from "@/components/bank-add-dialog";
import { PipelineBoard } from "@/components/pipeline-board";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { api } from "@/lib/api";
import type { Job } from "@/lib/job-types";
import {
  aiLevels,
  candidateSources,
  stages,
  type Ranking,
  type RankedApplication,
} from "@/lib/ranking-types";
import { t } from "@/i18n/vi";

export function JobDetail({ jobId }: { jobId: string }) {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState("candidates");
  const [pipelineVisited, setPipelineVisited] = useState(false);
  const [page, setPage] = useState(1);
  const [q, setQ] = useState("");
  const [level, setLevel] = useState("");
  const [stage, setStage] = useState("");
  const [source, setSource] = useState("");
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [selected, setSelected] = useState<RankedApplication | null>(null);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState(false);
  const [cloning, setCloning] = useState(false);
  const [cloneError, setCloneError] = useState(false);
  const drawerTrigger = useRef<HTMLButtonElement | null>(null);
  const job = useQuery({
    queryKey: ["job", jobId],
    queryFn: ({ signal }) => api<Job>(`/jobs/${jobId}`, { signal }),
    retry: false,
  });
  const ranking = useQuery({
    queryKey: ["job-ranking", jobId, page, q, level, stage, source],
    queryFn: ({ signal }) => {
      const params = new URLSearchParams({ page: String(page), page_size: "20", q });
      if (level) params.set("ai_level", level);
      if (stage) params.set("stage", stage);
      if (source) params.set("source", source);
      return api<Ranking>(`/jobs/${jobId}/applications?${params}`, { signal });
    },
    enabled: !!job.data && !job.isError,
    retry: false,
    refetchInterval: (query) => (query.state.error ? false : 3000),
  });
  async function cloneJob() {
    if (!job.data || cloning) return;
    setCloning(true);
    setCloneError(false);
    try {
      const created = await api<Job>(`/jobs/${jobId}/clone`, { method: "POST" });
      await queryClient.invalidateQueries({ queryKey: ["jobs"] });
      toast.success(t("jobs.cloned"));
      router.push(`/jobs/${created.id}/edit`);
    } catch {
      setCloneError(true);
    } finally {
      setCloning(false);
    }
  }
  async function exportExcel() {
    if (!job.data || exporting) return;
    if (!window.confirm(t("ranking.exportWarning"))) return;
    setExporting(true);
    setExportError(false);
    try {
      const path = source
        ? `/jobs/${jobId}/export.xlsx?source=${encodeURIComponent(source)}`
        : `/jobs/${jobId}/export.xlsx`;
      const blob = await api<Blob>(path, { responseType: "blob" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      const slug =
        job.data.title
          .normalize("NFKD")
          .replace(/[\u0300-\u036f]/g, "")
          .toLowerCase()
          .replace(/[^a-z0-9]+/g, "-")
          .replace(/^-|-$/g, "") || "job";
      const date = new Intl.DateTimeFormat("en-CA", {
        timeZone: "Asia/Ho_Chi_Minh",
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
      }).format(new Date());
      anchor.href = url;
      anchor.download = `ung-vien-${slug}-${date}.xlsx`;
      anchor.style.display = "none";
      document.body.append(anchor);
      anchor.click();
      anchor.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch {
      setExportError(true);
    } finally {
      setExporting(false);
    }
  }
  return (
    <div className="space-y-6">
      <QueryFeedback
        pending={job.isPending}
        error={job.error}
        retry={() => {
          void job.refetch();
        }}
      />
      {job.data && !job.isError && (
        <>
          <PageHeader
            title={job.data.title}
            description={`${job.data.hiring_unit_name} · ${job.data.owner_name}`}
            action={
              <div className="flex flex-wrap gap-2">
                <Button variant="outline" disabled={cloning} onClick={() => void cloneJob()}>
                  {cloning ? t("jobs.cloning") : t("jobs.clone")}
                </Button>
                <Button asChild variant="outline">
                  <Link href={`/jobs/${jobId}/edit`}>{t("jobs.edit")}</Link>
                </Button>
              </div>
            }
          />
          {cloneError && (
            <p role="alert" className="text-sm text-destructive">
              {t("jobs.cloneError")}
            </p>
          )}
          <p className="space-x-2 rounded-lg border bg-card p-4">
            <span>{t("jobs.inboundCode")}</span>
            <code className="select-all font-semibold">
              {`[JOB-${job.data.id.replaceAll("-", "").slice(0, 8).toUpperCase()}]`}
            </code>
            <span className="text-sm text-muted-foreground">{t("jobs.inboundHint")}</span>
          </p>
          <Tabs
            value={activeTab}
            onValueChange={(value) => {
              setActiveTab(value);
              if (value === "pipeline") setPipelineVisited(true);
            }}
          >
            <TabsList aria-label={t("ranking.tabs")}>
              <TabsTrigger value="candidates">{t("ranking.candidates")}</TabsTrigger>
              <TabsTrigger value="pipeline">{t("ranking.pipeline")}</TabsTrigger>
              <TabsTrigger value="info">{t("ranking.info")}</TabsTrigger>
            </TabsList>
            <TabsContent value="candidates" className="space-y-5 pt-4">
              <AddFromBank jobId={jobId} />
              <CvUpload jobId={jobId} />
              <div className="flex flex-wrap items-center gap-3">
                <Button variant="outline" disabled={exporting} onClick={() => void exportExcel()}>
                  {exporting ? t("ranking.exporting") : t("ranking.export")}
                </Button>
                {exportError && <p role="alert">{t("ranking.exportError")}</p>}
              </div>
              {ranking.data && !ranking.isError && <AiCounts counts={ranking.data.ai_counts} />}
              <div className="flex flex-wrap items-end gap-4 rounded-lg border bg-card p-4">
                <div className="min-w-48 flex-1 space-y-2">
                  <label htmlFor="candidate-search">{t("ranking.search")}</label>
                  <Input
                    id="candidate-search"
                    value={q}
                    maxLength={200}
                    onChange={(event) => {
                      setQ(event.target.value);
                      setSelectedIds([]);
                      setPage(1);
                    }}
                  />
                </div>
                <div className="space-y-2">
                  <label className="block" htmlFor="candidate-level">
                    {t("ranking.level")}
                  </label>
                  <select
                    id="candidate-level"
                    className="h-10 rounded-md border bg-background px-3"
                    value={level}
                    onChange={(event) => {
                      setLevel(event.target.value);
                      setSelectedIds([]);
                      setPage(1);
                    }}
                  >
                    <option value="">{t("ranking.allLevels")}</option>
                    {aiLevels.map((value) => (
                      <option key={value} value={value}>
                        {t(`ai.${value}`)}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-2">
                  <label className="block" htmlFor="candidate-stage">
                    {t("ranking.stage")}
                  </label>
                  <select
                    id="candidate-stage"
                    className="h-10 rounded-md border bg-background px-3"
                    value={stage}
                    onChange={(event) => {
                      setStage(event.target.value);
                      setSelectedIds([]);
                      setPage(1);
                    }}
                  >
                    <option value="">{t("ranking.allStages")}</option>
                    {stages.map((value) => (
                      <option key={value} value={value}>
                        {t(`stage.${value}`)}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-2">
                  <label className="block" htmlFor="candidate-source">
                    {t("bank.source")}
                  </label>
                  <select
                    id="candidate-source"
                    className="h-10 rounded-md border bg-background px-3"
                    value={source}
                    onChange={(event) => {
                      setSource(event.target.value);
                      setSelectedIds([]);
                      setPage(1);
                    }}
                  >
                    <option value="">{t("bank.allSources")}</option>
                    {candidateSources.map((value) => (
                      <option key={value} value={value}>
                        {t(`bank.source.${value}`)}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <BulkStageBar
                jobId={jobId}
                selectedIds={selectedIds}
                onClear={() => setSelectedIds([])}
              />
              <QueryFeedback
                pending={ranking.isPending}
                error={ranking.error}
                retry={() => {
                  void ranking.refetch();
                }}
              />
              {ranking.data && !ranking.isError && (
                <>
                  <div className="rounded-lg border bg-card">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>
                            <div className="flex items-center gap-2">
                              <input
                                type="checkbox"
                                className="h-4 w-4 rounded border-input"
                                aria-label={t("bulk.selectAll")}
                                disabled={ranking.data.items.length === 0}
                                checked={
                                  ranking.data.items.length > 0 &&
                                  ranking.data.items.every((item) => selectedIds.includes(item.id))
                                }
                                onChange={(event) => {
                                  if (event.target.checked) {
                                    setSelectedIds(ranking.data.items.map((item) => item.id));
                                  } else {
                                    setSelectedIds([]);
                                  }
                                }}
                              />
                              <span>{t("ranking.name")}</span>
                            </div>
                          </TableHead>
                          {(["level", "skills", "years", "stage", "received"] as const).map(
                            (key) => (
                              <TableHead key={key}>{t(`ranking.${key}`)}</TableHead>
                            ),
                          )}
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {ranking.data.items.length === 0 && (
                          <TableRow>
                            <TableCell colSpan={6} className="py-10 text-center">
                              <p>
                                {t(
                                  q || stage || level || source
                                    ? "ranking.noMatches"
                                    : "ranking.empty",
                                )}
                              </p>
                              <p className="mt-2 text-sm text-muted-foreground">
                                {t(
                                  q || stage || level || source
                                    ? "ranking.filterHint"
                                    : "ranking.emptyHint",
                                )}
                              </p>
                            </TableCell>
                          </TableRow>
                        )}
                        {ranking.data.items.map((row) => {
                          const checked = selectedIds.includes(row.id);
                          return (
                            <TableRow
                              key={row.id}
                              className="cursor-pointer"
                              onClick={(event) => {
                                drawerTrigger.current = event.currentTarget.querySelector("button");
                                setSelected(row);
                              }}
                            >
                              <TableCell
                                className="max-w-60 font-medium"
                                title={row.candidate_name}
                              >
                                <div className="flex items-center gap-2">
                                  <input
                                    type="checkbox"
                                    className="h-4 w-4 shrink-0 rounded border-input"
                                    aria-label={`${t("bulk.selectOne")} ${row.candidate_name}`}
                                    checked={checked}
                                    onClick={(event) => event.stopPropagation()}
                                    onChange={(event) => {
                                      setSelectedIds((prev) =>
                                        event.target.checked
                                          ? prev.includes(row.id)
                                            ? prev
                                            : [...prev, row.id]
                                          : prev.filter((id) => id !== row.id),
                                      );
                                    }}
                                  />
                                  <div className="min-w-0">
                                    <button
                                      className="block max-w-48 truncate text-left text-primary underline-offset-4 hover:underline focus-visible:underline"
                                      onClick={(event) => {
                                        event.stopPropagation();
                                        drawerTrigger.current = event.currentTarget;
                                        setSelected(row);
                                      }}
                                    >
                                      {row.candidate_name}
                                    </button>
                                    {row.source && (
                                      <span className="block text-xs font-normal text-muted-foreground">
                                        {t(`bank.source.${row.source}`)}
                                      </span>
                                    )}
                                  </div>
                                </div>
                              </TableCell>
                              <TableCell>
                                {row.ai_status === "done" && row.ai_level ? (
                                  <AiLevelBadge level={row.ai_level} />
                                ) : (
                                  <span
                                    className={
                                      row.ai_status === "failed"
                                        ? "text-destructive"
                                        : "text-muted-foreground"
                                    }
                                  >
                                    {t(
                                      row.ai_status === "failed"
                                        ? "ranking.aiFailed"
                                        : "upload.scoring",
                                    )}
                                  </span>
                                )}
                              </TableCell>
                              <TableCell
                                className="max-w-52 truncate"
                                title={row.skills.join(", ")}
                              >
                                {row.skills.slice(0, 4).join(", ") || t("ranking.unknown")}
                              </TableCell>
                              <TableCell>
                                {row.years_experience === null
                                  ? t("ranking.unknown")
                                  : new Intl.NumberFormat("vi-VN").format(
                                      Number(row.years_experience),
                                    )}
                              </TableCell>
                              <TableCell>{t(`stage.${row.stage}`)}</TableCell>
                              <TableCell>
                                {new Intl.DateTimeFormat("vi-VN", {
                                  timeZone: "Asia/Ho_Chi_Minh",
                                }).format(new Date(row.created_at))}
                              </TableCell>
                            </TableRow>
                          );
                        })}
                      </TableBody>
                    </Table>
                  </div>
                  <div className="flex items-center justify-end gap-3">
                    <span className="text-sm text-muted-foreground">
                      {t("ranking.total")}
                      {ranking.data.total}
                    </span>
                    <Button
                      variant="outline"
                      disabled={page === 1}
                      onClick={() => {
                        setSelectedIds([]);
                        setPage(page - 1);
                      }}
                    >
                      {t("users.previous")}
                    </Button>
                    <Button
                      variant="outline"
                      disabled={page * 20 >= ranking.data.total}
                      onClick={() => {
                        setSelectedIds([]);
                        setPage(page + 1);
                      }}
                    >
                      {t("users.next")}
                    </Button>
                  </div>
                </>
              )}
            </TabsContent>
            <TabsContent value="pipeline" forceMount className="data-[state=inactive]:hidden">
              {pipelineVisited && (
                <PipelineBoard key={jobId} jobId={jobId} active={activeTab === "pipeline"} />
              )}
            </TabsContent>
            <TabsContent value="info" className="space-y-4 rounded-lg border bg-card p-6">
              <p className="whitespace-pre-wrap">{job.data.description || t("ranking.unknown")}</p>
              <h2 className="font-semibold">{t("jobs.must_have")}</h2>
              <ul className="list-inside list-disc">
                {job.data.must_have.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
              <h2 className="font-semibold">{t("jobs.nice_to_have")}</h2>
              <ul className="list-inside list-disc">
                {job.data.nice_to_have.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
              <Button asChild variant="outline">
                <Link href={`/jobs/${jobId}/edit`}>{t("jobs.edit")}</Link>
              </Button>
              <JobPublicationsCard jobId={jobId} jobStatus={job.data.status} />
            </TabsContent>
          </Tabs>
        </>
      )}
      <Sheet
        open={selected !== null}
        onOpenChange={(open) => {
          if (!open) setSelected(null);
        }}
      >
        <SheetContent
          className="w-[94vw] overflow-y-auto sm:max-w-[1200px]"
          onCloseAutoFocus={(event) => {
            event.preventDefault();
            drawerTrigger.current?.focus();
          }}
        >
          <SheetHeader>
            <SheetTitle>
              {ranking.data?.items.find((row) => row.id === selected?.id)?.candidate_name ??
                selected?.candidate_name ??
                t("ranking.profile")}
            </SheetTitle>
            <SheetDescription>{t("profile.aiHint")}</SheetDescription>
          </SheetHeader>
          {selected && <CandidateProfile key={selected.id} applicationId={selected.id} />}
        </SheetContent>
      </Sheet>
    </div>
  );
}
