"use client";

import { useCallback, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  CheckCircle2,
  FileArchive,
  Loader2,
  UploadCloud,
} from "lucide-react";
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
  formatFileSize,
  titleFromZipFilename,
  validateZipFile,
} from "@/lib/validators/upload";
import {
  runZipUploadFlow,
  type UploadFlowProgress,
} from "@/services/project-upload";
import { MAX_UPLOAD_SIZE_BYTES } from "@projiverse/shared";
import { cn } from "@/lib/utils";

interface ZipUploadCardProps {
  disabled?: boolean;
  onSubmittingChange?: (submitting: boolean) => void;
  onSecretsDetected?: (detected: boolean) => void;
}

const MAX_MB = Math.round(MAX_UPLOAD_SIZE_BYTES / (1024 * 1024));

export function ZipUploadCard({
  disabled = false,
  onSubmittingChange,
  onSecretsDetected,
}: ZipUploadCardProps) {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [progress, setProgress] = useState<UploadFlowProgress | null>(null);
  const [success, setSuccess] = useState(false);

  const setSubmitting = useCallback(
    (value: boolean) => {
      setIsSubmitting(value);
      onSubmittingChange?.(value);
    },
    [onSubmittingChange],
  );

  function applyFile(selected: File | null) {
    if (!selected) return;
    const result = validateZipFile(selected);
    if (!result.valid) {
      setFile(null);
      setValidationError(result.error ?? "Invalid file.");
      return;
    }
    setFile(selected);
    setValidationError(null);
    setSuccess(false);
  }

  function handleDrop(event: React.DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setIsDragging(false);
    if (disabled || isSubmitting) return;
    applyFile(event.dataTransfer.files?.[0] ?? null);
  }

  async function handleUpload() {
    if (!file || isSubmitting) return;

    const validation = validateZipFile(file);
    if (!validation.valid) {
      setValidationError(validation.error ?? "Invalid file.");
      return;
    }

    setSubmitting(true);
    setValidationError(null);
    setProgress({
      phase: "creating",
      uploadPercent: 0,
      message: "Preparing upload…",
    });

    try {
      const projectId = await runZipUploadFlow(
        file,
        titleFromZipFilename(file.name),
        setProgress,
        (count) => {
          if (count > 0) onSecretsDetected?.(true);
        },
      );

      setSuccess(true);
      toast.success("Project uploaded successfully", {
        description: "Analysis is starting. Taking you to the processing page…",
      });

      setTimeout(() => {
        router.push(`/projects/${projectId}/processing`);
      }, 600);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Upload failed. Please try again.";
      setValidationError(message);
      toast.error("Upload failed", { description: message });
      setProgress(null);
      setSubmitting(false);
    }
  }

  const uploadDisabled = disabled || isSubmitting || !file || success;

  return (
    <Card className="flex h-full flex-col overflow-hidden border-primary/10 shadow-card">
      <CardHeader>
        <div className="flex items-center gap-3">
          <div className="flex size-11 items-center justify-center rounded-2xl bg-primary/10 text-primary">
            <FileArchive className="size-5" />
          </div>
          <div>
            <CardTitle>Upload ZIP</CardTitle>
            <CardDescription>
              Upload your project folder as a .zip archive
            </CardDescription>
          </div>
        </div>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col gap-4">
        <div
          onDragOver={(event) => {
            event.preventDefault();
            if (!disabled && !isSubmitting) setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          className={cn(
            "rounded-2xl border-2 border-dashed p-8 text-center transition-colors",
            isDragging
              ? "border-primary bg-primary/5"
              : "border-primary/25 bg-primary/[0.03]",
            (disabled || isSubmitting) && "pointer-events-none opacity-60",
          )}
        >
          <UploadCloud className="mx-auto mb-3 size-10 text-primary" />
          <p className="text-sm font-medium">Drag & drop your project ZIP here</p>
          <p className="mt-1 text-xs text-muted-foreground">
            .zip only · max {MAX_MB} MB
          </p>
          <Button
            type="button"
            variant="outline"
            className="mt-4"
            disabled={disabled || isSubmitting}
            onClick={() => inputRef.current?.click()}
          >
            Browse files
          </Button>
          <Input
            ref={inputRef}
            type="file"
            accept=".zip,application/zip"
            className="hidden"
            onChange={(event) => applyFile(event.target.files?.[0] ?? null)}
          />
        </div>

        {file ? (
          <div className="rounded-xl border bg-muted/30 px-4 py-3">
            <p className="text-sm font-medium">{file.name}</p>
            <p className="text-xs text-muted-foreground">{formatFileSize(file.size)}</p>
          </div>
        ) : null}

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
            Upload complete — redirecting to processing…
          </div>
        ) : null}

        <Button
          className="mt-auto w-full"
          disabled={uploadDisabled}
          onClick={handleUpload}
        >
          {isSubmitting ? (
            <>
              <Loader2 className="animate-spin" />
              Uploading…
            </>
          ) : (
            <>
              <UploadCloud className="size-4" />
              Upload & analyze
            </>
          )}
        </Button>
      </CardContent>
    </Card>
  );
}
