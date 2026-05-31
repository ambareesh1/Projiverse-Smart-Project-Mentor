"use client";

import { useState } from "react";
import { Shield, Sparkles } from "lucide-react";

import { GitHubImportCard } from "@/components/project/GitHubImportCard";
import { ZipUploadCard } from "@/components/project/ZipUploadCard";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";

export function ProjectUploadSection() {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [secretsDetected, setSecretsDetected] = useState(false);

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <ZipUploadCard
          disabled={isSubmitting}
          onSubmittingChange={setIsSubmitting}
          onSecretsDetected={setSecretsDetected}
        />
        <GitHubImportCard
          disabled={isSubmitting}
          onSubmittingChange={setIsSubmitting}
          onSecretsDetected={setSecretsDetected}
        />
      </div>

      <Alert variant="warning">
        <Shield className="size-4" />
        <AlertDescription>
          Secrets detected and redacted before AI analysis.
        </AlertDescription>
      </Alert>

      {secretsDetected ? (
        <Alert variant="warning">
          <Shield className="size-4" />
          <AlertTitle>Secrets found in your upload</AlertTitle>
          <AlertDescription>
            We detected possible credentials in your project files. They were
            redacted automatically and will not be sent to the AI.
          </AlertDescription>
        </Alert>
      ) : null}

      <Alert variant="info">
        <Sparkles className="size-4" />
        <AlertTitle>What happens after upload?</AlertTitle>
        <AlertDescription>
          Projiverse creates your project, ingests the files, scans for secrets,
          then starts the full analysis pipeline automatically. You will land on
          the processing page to track progress — no need to click process
          separately.
        </AlertDescription>
      </Alert>
    </div>
  );
}
