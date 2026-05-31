"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { CheckCircle2, Github, Loader2, Sparkles } from "lucide-react";
import { toast } from "sonner";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { ApiClientError } from "@/lib/api/types";
import {
  titleFromGitHubUrl,
  validateGitHubUrl,
} from "@/lib/validators/github-url";
import {
  runGitHubImportFlow,
  type UploadFlowProgress,
} from "@/services/project-upload";

interface GitHubImportCardProps {
  disabled?: boolean;
  onSubmittingChange?: (submitting: boolean) => void;
  onSecretsDetected?: (detected: boolean) => void;
}

export function GitHubImportCard({
  disabled = false,
  onSubmittingChange,
  onSecretsDetected,
}: GitHubImportCardProps) {
  const router = useRouter();
  const [repoUrl, setRepoUrl] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [progress, setProgress] = useState<UploadFlowProgress | null>(null);
  const [success, setSuccess] = useState(false);

  function setSubmitting(value: boolean) {
    setIsSubmitting(value);
    onSubmittingChange?.(value);
  }

  async function handleImport() {
    if (isSubmitting) return;

    const validation = validateGitHubUrl(repoUrl);
    if (!validation.valid || !validation.normalizedUrl) {
      setValidationError(validation.error ?? "Invalid GitHub URL.");
      return;
    }

    setSubmitting(true);
    setValidationError(null);
    setProgress({
      phase: "creating",
      uploadPercent: 0,
      message: "Preparing import…",
    });

    try {
      const projectId = await runGitHubImportFlow(
        validation.normalizedUrl,
        titleFromGitHubUrl(repoUrl),
        setProgress,
        (count) => {
          if (count > 0) onSecretsDetected?.(true);
        },
      );

      setSuccess(true);
      toast.success("Repository imported successfully", {
        description: "Analysis is starting. Taking you to the processing page…",
      });

      setTimeout(() => {
        router.push(`/projects/${projectId}/processing`);
      }, 600);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Import failed. Please try again.";
      setValidationError(message);
      toast.error("Import failed", { description: message });
      setProgress(null);
      setSubmitting(false);
    }
  }

  const importDisabled =
    disabled || isSubmitting || !repoUrl.trim() || success;

  return (
    <Card className="flex h-full flex-col overflow-hidden border-primary/10 shadow-card">
      <CardHeader>
        <div className="flex items-center gap-3">
          <div className="flex size-11 items-center justify-center rounded-2xl bg-slate-900 text-white">
            <Github className="size-5" />
          </div>
          <div>
            <CardTitle>Import from GitHub</CardTitle>
            <CardDescription>
              Paste a public repository link to import your code
            </CardDescription>
          </div>
        </div>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col gap-4">
        <div className="space-y-2">
          <label htmlFor="github-url" className="text-sm font-medium">
            GitHub repository URL
          </label>
          <Input
            id="github-url"
            placeholder="https://github.com/username/repository"
            value={repoUrl}
            disabled={disabled || isSubmitting || success}
            onChange={(event) => {
              setRepoUrl(event.target.value);
              setValidationError(null);
            }}
          />
          <p className="text-xs leading-5 text-muted-foreground">
            Public GitHub repositories are supported now. Private repository
            support will be added later.
          </p>
        </div>

        {validationError ? (
          <Alert variant="destructive">
            <AlertDescription>{validationError}</AlertDescription>
          </Alert>
        ) : null}

        {progress ? (
          <div className="space-y-2 rounded-xl border bg-white px-4 py-3">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium text-muted-foreground">
                {progress.message}
              </span>
              <span className="text-muted-foreground">{progress.uploadPercent}%</span>
            </div>
            <Progress value={progress.uploadPercent} className="h-2" />
          </div>
        ) : null}

        {success ? (
          <div className="flex items-center gap-2 rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
            <CheckCircle2 className="size-4 shrink-0" />
            Import complete — redirecting to processing…
          </div>
        ) : null}

        <div className="mt-auto rounded-xl border border-highlight/30 bg-highlight/10 px-4 py-3 text-xs text-highlight-foreground">
          <div className="mb-1 flex items-center gap-1.5 font-medium">
            <Sparkles className="size-3.5" />
            Tip
          </div>
          Use the main repository URL, not a file or folder link inside the repo.
        </div>

        <Button
          className="w-full"
          disabled={importDisabled}
          onClick={handleImport}
        >
          {isSubmitting ? (
            <>
              <Loader2 className="animate-spin" />
              Importing…
            </>
          ) : (
            <>
              <Github className="size-4" />
              Import & analyze
            </>
          )}
        </Button>
      </CardContent>
    </Card>
  );
}
