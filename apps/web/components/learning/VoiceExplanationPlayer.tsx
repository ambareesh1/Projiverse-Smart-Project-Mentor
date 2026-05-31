"use client";

import { useCallback, useRef, useState } from "react";
import { Headphones, Loader2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Alert, AlertDescription } from "@/components/ui/alert";
import {
  fetchVoiceExplanation,
  type VoiceExplanationResponse,
} from "@/services/voice-explanation";
import { ApiClientError } from "@/lib/api/types";

interface VoiceExplanationPlayerProps {
  projectId: string;
  explanationId: string;
  sectionTitle: string;
}

export function VoiceExplanationPlayer({
  projectId,
  explanationId,
  sectionTitle,
}: VoiceExplanationPlayerProps) {
  const audioRef = useRef<HTMLAudioElement>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [voiceData, setVoiceData] = useState<VoiceExplanationResponse | null>(null);

  const handleListen = useCallback(async () => {
    if (voiceData?.audio_url && audioRef.current) {
      audioRef.current.play().catch(() => {
        setError("Could not play audio. Try tapping Listen again.");
      });
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const result = await fetchVoiceExplanation(projectId, explanationId);
      setVoiceData(result);
      requestAnimationFrame(() => {
        audioRef.current?.play().catch(() => {
          setError("Audio is ready — press play on the player below.");
        });
      });
    } catch (err) {
      const message =
        err instanceof ApiClientError
          ? err.message
          : "Voice is unavailable right now. You can keep reading the text explanation.";
      setError(message);
    } finally {
      setLoading(false);
    }
  }, [explanationId, projectId, voiceData]);

  return (
    <div className="space-y-3 rounded-xl border border-dashed border-primary/20 bg-primary/5 p-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-sm font-medium">Prefer listening?</p>
          <p className="text-xs text-muted-foreground">
            Voice is generated on demand to save AI credits.
          </p>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={handleListen}
          disabled={loading}
          className="shrink-0"
        >
          {loading ? (
            <Loader2 className="size-4 animate-spin" />
          ) : (
            <Headphones className="size-4" />
          )}
          {loading ? "Generating…" : voiceData ? "Listen again" : "Listen"}
        </Button>
      </div>

      {error ? (
        <Alert variant="warning">
          <AlertDescription className="text-sm">{error}</AlertDescription>
        </Alert>
      ) : null}

      {voiceData ? (
        <div className="space-y-2">
          <audio
            ref={audioRef}
            controls
            preload="metadata"
            className="w-full"
            src={voiceData.audio_url}
            aria-label={`Voice explanation for ${sectionTitle}`}
          />
          {voiceData.from_cache ? (
            <p className="text-xs text-muted-foreground">Loaded from cache — no new credits used.</p>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
