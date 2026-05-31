"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { ExternalLink, Loader2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { mapTechStackSummary } from "@/lib/tech-stack-mapper";
import { fetchAdminProjects, type ReviewStatus } from "@/services/admin-review";

const REVIEW_LABEL: Record<ReviewStatus, string> = {
  pending: "Pending",
  approved: "Approved",
  needs_changes: "Needs changes",
};

function reviewVariant(status: ReviewStatus): "default" | "outline" | "destructive" {
  if (status === "approved") return "default";
  if (status === "needs_changes") return "destructive";
  return "outline";
}

export function AdminProjectsTable() {
  const [status, setStatus] = useState("");
  const [reviewStatus, setReviewStatus] = useState("");
  const [techStack, setTechStack] = useState("");

  const query = useQuery({
    queryKey: ["admin-projects", status, reviewStatus, techStack],
    queryFn: () =>
      fetchAdminProjects({
        status: status || undefined,
        review_status: reviewStatus || undefined,
        tech_stack: techStack || undefined,
      }),
  });

  const rows = useMemo(() => query.data?.items ?? [], [query.data?.items]);

  const techBadges = useMemo(
    () =>
      rows.map((row) => {
        const stack = mapTechStackSummary(row.tech_stack_summary);
        if (!stack) return [];
        return [
          ...(stack.frontend ?? []),
          ...(stack.backend ?? []),
          ...(stack.database ?? []),
        ].slice(0, 3);
      }),
    [rows],
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Project review queue</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Review AI-generated explanations before publishing paid projects.
        </p>
      </div>

      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Filters</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-3 sm:grid-cols-3">
          <select
            className="h-10 rounded-xl border bg-white px-3 text-sm"
            value={status}
            onChange={(event) => setStatus(event.target.value)}
          >
            <option value="">All processing statuses</option>
            <option value="completed">Completed</option>
            <option value="processing">Processing</option>
            <option value="failed">Failed</option>
          </select>
          <select
            className="h-10 rounded-xl border bg-white px-3 text-sm"
            value={reviewStatus}
            onChange={(event) => setReviewStatus(event.target.value)}
          >
            <option value="">All review statuses</option>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="needs_changes">Needs changes</option>
          </select>
          <Input
            placeholder="Filter tech stack (e.g. react)"
            value={techStack}
            onChange={(event) => setTechStack(event.target.value)}
          />
        </CardContent>
      </Card>

      <Card className="overflow-hidden">
        {query.isLoading ? (
          <div className="flex items-center justify-center gap-2 py-16 text-sm text-muted-foreground">
            <Loader2 className="size-4 animate-spin" />
            Loading projects…
          </div>
        ) : query.isError ? (
          <div className="py-16 text-center text-sm text-destructive">
            {(query.error as Error).message}
          </div>
        ) : rows.length === 0 ? (
          <div className="py-16 text-center text-sm text-muted-foreground">
            No projects match your filters.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[960px] text-left text-sm">
              <thead className="border-b bg-muted/40 text-xs uppercase tracking-wide text-muted-foreground">
                <tr>
                  <th className="px-4 py-3 font-medium">Project</th>
                  <th className="px-4 py-3 font-medium">Owner</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Review</th>
                  <th className="px-4 py-3 font-medium">Tech stack</th>
                  <th className="px-4 py-3 font-medium">Sections</th>
                  <th className="px-4 py-3 font-medium">Created</th>
                  <th className="px-4 py-3 font-medium" />
                </tr>
              </thead>
              <tbody>
                {rows.map((row, index) => (
                  <tr key={row.id} className="border-b last:border-none hover:bg-muted/20">
                    <td className="px-4 py-3 font-medium">{row.title}</td>
                    <td className="px-4 py-3">
                      <div>{row.owner_name}</div>
                      <div className="text-xs text-muted-foreground">{row.owner_email}</div>
                    </td>
                    <td className="px-4 py-3 capitalize">{row.status}</td>
                    <td className="px-4 py-3">
                      <Badge variant={reviewVariant(row.review_status)}>
                        {REVIEW_LABEL[row.review_status]}
                      </Badge>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {(techBadges[index] ?? []).map((item) => (
                          <Badge key={item} variant="outline" className="text-xs">
                            {item}
                          </Badge>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3">{row.sections_count}</td>
                    <td className="px-4 py-3 text-muted-foreground">
                      {new Date(row.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3">
                      <Button asChild size="sm" variant="outline">
                        <Link href={`/admin/projects/${row.id}/review`}>
                          Review
                          <ExternalLink className="size-3.5" />
                        </Link>
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
