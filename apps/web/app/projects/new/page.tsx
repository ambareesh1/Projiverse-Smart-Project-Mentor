import { GraduationCap, Sparkles } from "lucide-react";

import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/common/PageHeader";
import { ProjectUploadSection } from "@/components/project/ProjectUploadSection";

export default function NewProjectPage() {
  return (
    <AppShell>
      <div className="page-shell max-w-5xl">
        <PageHeader
          eyebrow="Step 1 · Upload"
          eyebrowIcon={Sparkles}
          title="Share your project with your mentor"
          description="Upload a ZIP or import from GitHub. We'll read your code safely and explain it step by step — no jargon overload."
        />

        <div className="rounded-3xl border border-primary/10 bg-white/70 p-1 shadow-card">
          <ProjectUploadSection />
        </div>

        <div className="flex items-start gap-3 rounded-2xl border border-primary/10 bg-primary/[0.03] px-4 py-4 text-sm text-muted-foreground">
          <GraduationCap className="mt-0.5 size-4 shrink-0 text-primary" />
          <p>
            Tip: Include your README and source folders. We automatically skip heavy folders
            like <span className="font-mono text-xs">node_modules</span> and scan for secrets
            before any AI analysis.
          </p>
        </div>
      </div>
    </AppShell>
  );
}
