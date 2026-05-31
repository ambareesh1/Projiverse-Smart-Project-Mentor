"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Check, Loader2, RefreshCw, Save, XCircle } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import {
  approveAdminExplanation,
  approveAdminProject,
  editAdminExplanation,
  fetchAdminReview,
  hideAdminGlossaryTerm,
  markAdminExplanationNeedsChanges,
  markAdminProjectNeedsChanges,
  qualityBadgeLabel,
  qualityBadgeVariant,
  regenerateAdminExplanation,
  type AdminExplanation,
} from "@/services/admin-review";

interface AdminReviewViewProps {
  projectId: string;
}

export function AdminReviewView({ projectId }: AdminReviewViewProps) {
  const queryClient = useQueryClient();
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["admin-review", projectId],
    queryFn: () => fetchAdminReview(projectId),
  });

  const invalidate = () =>
    queryClient.invalidateQueries({ queryKey: ["admin-review", projectId] });

  const approveProject = useMutation({
    mutationFn: () => approveAdminProject(projectId),
    onSuccess: () => {
      toast.success("Project approved");
      invalidate();
    },
  });

  const needsChangesProject = useMutation({
    mutationFn: () => markAdminProjectNeedsChanges(projectId),
    onSuccess: () => {
      toast.success("Project marked as needs changes");
      invalidate();
    },
  });

  if (isLoading) {
    return (
      <div className="flex items-center gap-2 py-20 text-muted-foreground">
        <Loader2 className="size-4 animate-spin" />
        Loading review detail…
      </div>
    );
  }

  if (isError || !data) {
    return (
      <Alert variant="destructive">
        <AlertTitle>Could not load review</AlertTitle>
        <AlertDescription>{(error as Error)?.message ?? "Unknown error"}</AlertDescription>
      </Alert>
    );
  }

  const lowConfidenceCount = data.explanations.filter(
    (item) => item.quality_badge === "low_confidence" || item.low_confidence,
  ).length;
  const needsReviewCount = data.explanations.filter(
    (item) => item.quality_badge === "needs_review",
  ).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">{data.title}</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {data.owner_name} · {data.owner_email}
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Badge variant="outline" className="capitalize">
              {data.status}
            </Badge>
            <Badge variant="outline">{data.review_status.replace("_", " ")}</Badge>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            onClick={() => approveProject.mutate()}
            disabled={approveProject.isPending}
          >
            <Check className="size-4" />
            Approve project
          </Button>
          <Button
            variant="outline"
            onClick={() => needsChangesProject.mutate()}
            disabled={needsChangesProject.isPending}
          >
            <XCircle className="size-4" />
            Mark needs review
          </Button>
        </div>
      </div>

      {lowConfidenceCount > 0 ? (
        <Alert variant="warning">
          <AlertTriangle className="size-4" />
          <AlertTitle>Low Confidence sections detected</AlertTitle>
          <AlertDescription>
            {lowConfidenceCount} section(s) scored below 60% and need careful review.
          </AlertDescription>
        </Alert>
      ) : null}

      {needsReviewCount > 0 ? (
        <Alert variant="warning">
          <AlertTriangle className="size-4" />
          <AlertTitle>Sections need review</AlertTitle>
          <AlertDescription>
            {needsReviewCount} section(s) passed basic checks but could be improved before publishing.
          </AlertDescription>
        </Alert>
      ) : null}

      <div className="grid gap-6 xl:grid-cols-[2fr_1fr]">
        <div className="space-y-4">
          <h2 className="text-lg font-semibold">Generated explanations</h2>
          {data.explanations.map((section) => (
            <AdminSectionCard
              key={section.id}
              projectId={projectId}
              section={section}
              onUpdated={invalidate}
            />
          ))}
        </div>

        <div className="space-y-4">
          {data.code_intelligence ? (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Code intelligence</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm leading-6">
                <p>{data.code_intelligence.summary}</p>
                <p className="text-muted-foreground">
                  {data.code_intelligence.api_endpoints_count} API endpoints ·{" "}
                  {data.code_intelligence.database_entities_count} DB entities ·{" "}
                  {data.code_intelligence.relationships_count} relationships
                </p>
              </CardContent>
            </Card>
          ) : null}

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Diagrams ({data.diagrams.length})</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              {data.diagrams.length === 0 ? (
                <p className="text-muted-foreground">No diagrams generated.</p>
              ) : (
                data.diagrams.map((diagram) => (
                  <div key={diagram.id} className="rounded-lg border p-3">
                    <p className="font-medium">{diagram.title}</p>
                    <p className="text-xs text-muted-foreground">{diagram.diagram_type}</p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Glossary ({data.glossary.length})</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {data.glossary.map((term) => (
                <GlossaryReviewRow
                  key={term.id}
                  projectId={projectId}
                  term={term}
                  onUpdated={invalidate}
                />
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Processing logs</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              {data.processing_jobs.map((job) => (
                <div key={job.id} className="rounded-lg border p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium capitalize">{job.job_type.replace("_", " ")}</span>
                    <Badge variant="outline">{job.status}</Badge>
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {job.current_step ?? "—"} · {job.progress_percentage}%
                  </p>
                  {job.error_message ? (
                    <p className="mt-1 text-xs text-destructive">{job.error_message}</p>
                  ) : null}
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

function AdminSectionCard({
  projectId,
  section,
  onUpdated,
}: {
  projectId: string;
  section: AdminExplanation;
  onUpdated: () => void;
}) {
  const [editing, setEditing] = useState(false);
  const [simple, setSimple] = useState(section.simple_explanation);

  const approve = useMutation({
    mutationFn: () => approveAdminExplanation(projectId, section.id),
    onSuccess: () => {
      toast.success("Section approved");
      onUpdated();
    },
  });

  const needsChanges = useMutation({
    mutationFn: () => markAdminExplanationNeedsChanges(projectId, section.id),
    onSuccess: () => {
      toast.success("Section flagged");
      onUpdated();
    },
  });

  const regenerate = useMutation({
    mutationFn: () => regenerateAdminExplanation(projectId, section.id),
    onSuccess: () => {
      toast.success("Section regenerated");
      onUpdated();
    },
  });

  const saveEdit = useMutation({
    mutationFn: () =>
      editAdminExplanation(projectId, section.id, { simple_explanation: simple }),
    onSuccess: () => {
      toast.success("Section saved");
      setEditing(false);
      onUpdated();
    },
  });

  return (
    <Card
      className={
        section.quality_badge === "low_confidence" || section.low_confidence
          ? "border-amber-300"
          : section.quality_badge === "needs_review"
            ? "border-amber-100"
            : undefined
      }
    >
      <CardHeader className="pb-3">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <CardTitle className="text-base">{section.title}</CardTitle>
            <p className="text-xs text-muted-foreground">{section.section_type}</p>
          </div>
          <div className="flex flex-wrap gap-1">
            <Badge variant="outline">{section.review_status.replace("_", " ")}</Badge>
            <Badge variant={qualityBadgeVariant(section.quality_badge)}>
              {qualityBadgeLabel(section.quality_badge)}
            </Badge>
            {section.quality_score != null ? (
              <Badge variant="outline">{Math.round(section.quality_score * 100)}%</Badge>
            ) : null}
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {section.quality_notes && section.quality_notes.length > 0 ? (
          <Alert variant={section.quality_badge === "good" ? "default" : "warning"}>
            <AlertDescription className="text-xs">
              <ul className="list-disc space-y-1 pl-4">
                {section.quality_notes.map((note) => (
                  <li key={note}>{note}</li>
                ))}
              </ul>
            </AlertDescription>
          </Alert>
        ) : section.quality_badge === "low_confidence" || section.low_confidence ? (
          <Alert variant="warning">
            <AlertDescription className="text-xs">
              This section may be incomplete or weak — review carefully before approval.
            </AlertDescription>
          </Alert>
        ) : null}

        {editing ? (
          <Textarea
            value={simple}
            onChange={(event) => setSimple(event.target.value)}
            className="min-h-40"
          />
        ) : (
          <p className="text-sm leading-7 whitespace-pre-wrap">{section.simple_explanation}</p>
        )}

        <div className="flex flex-wrap gap-2">
          <Button size="sm" onClick={() => approve.mutate()} disabled={approve.isPending}>
            Approve
          </Button>
          <Button
            size="sm"
            variant="outline"
            onClick={() => needsChanges.mutate()}
            disabled={needsChanges.isPending}
          >
            Needs review
          </Button>
          <Button
            size="sm"
            variant="outline"
            onClick={() => regenerate.mutate()}
            disabled={regenerate.isPending}
          >
            <RefreshCw className="size-3.5" />
            Regenerate
          </Button>
          {editing ? (
            <Button size="sm" onClick={() => saveEdit.mutate()} disabled={saveEdit.isPending}>
              <Save className="size-3.5" />
              Save edit
            </Button>
          ) : (
            <Button size="sm" variant="ghost" onClick={() => setEditing(true)}>
              Edit manually
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  );
}

function GlossaryReviewRow({
  projectId,
  term,
  onUpdated,
}: {
  projectId: string;
  term: { id: string; term: string; simple_meaning: string; is_hidden: boolean };
  onUpdated: () => void;
}) {
  const hide = useMutation({
    mutationFn: () => hideAdminGlossaryTerm(projectId, term.id),
    onSuccess: () => {
      toast.success("Term hidden from students");
      onUpdated();
    },
  });

  return (
    <div className="rounded-lg border p-3 text-sm">
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="font-medium">{term.term}</p>
          <p className="text-xs text-muted-foreground">{term.simple_meaning}</p>
        </div>
        {term.is_hidden ? (
          <Badge variant="outline">Hidden</Badge>
        ) : (
          <Button size="sm" variant="outline" onClick={() => hide.mutate()} disabled={hide.isPending}>
            Hide
          </Button>
        )}
      </div>
    </div>
  );
}
