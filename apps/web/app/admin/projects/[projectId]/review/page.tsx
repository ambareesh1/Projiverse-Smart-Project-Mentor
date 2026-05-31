"use client";

import Link from "next/link";
import { use } from "react";
import { ArrowLeft } from "lucide-react";

import { AdminReviewView } from "@/components/admin/AdminReviewView";
import { AdminShell } from "@/components/admin/AdminShell";
import { Button } from "@/components/ui/button";

export default function AdminProjectReviewPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = use(params);

  return (
    <AdminShell>
      <div className="mb-4">
        <Button asChild variant="ghost" size="sm">
          <Link href="/admin/projects">
            <ArrowLeft className="size-4" />
            Back to queue
          </Link>
        </Button>
      </div>
      <AdminReviewView projectId={projectId} />
    </AdminShell>
  );
}
