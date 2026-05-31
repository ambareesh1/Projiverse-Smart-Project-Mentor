import { apiPostJson } from "@/lib/api/http";

export interface VoiceExplanationRequest {
  voice_provider?: string;
  voice_model?: string;
  language?: string;
  voice_style?: string;
}

export interface VoiceExplanationResponse {
  id: string;
  project_id: string;
  explanation_id: string;
  voice_provider: string;
  voice_model: string;
  language: string;
  script_text: string;
  audio_url: string;
  duration_seconds: number | null;
  from_cache: boolean;
  created_at: string;
}

export async function fetchVoiceExplanation(
  projectId: string,
  explanationId: string,
  body: VoiceExplanationRequest = {},
): Promise<VoiceExplanationResponse> {
  const response = await apiPostJson<VoiceExplanationResponse>(
    `/projects/${projectId}/explanations/${explanationId}/voice`,
    {
      voice_provider: "elevenlabs",
      voice_model: "default",
      language: "en",
      voice_style: "mentor",
      ...body,
    },
  );
  return response.data;
}
