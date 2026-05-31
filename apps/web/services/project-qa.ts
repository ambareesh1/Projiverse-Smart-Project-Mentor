import { apiPostJson } from "@/lib/api/http";
import type { AnswerLevel } from "@/types/project";

export interface RelatedFileRef {
  path: string;
  role?: string | null;
  language?: string | null;
  relevance?: string | null;
}

export interface AskQuestionResult {
  questionId: string;
  answer: string;
  simpleSummary: string;
  relatedFiles: RelatedFileRef[];
  relatedTerms: string[];
  suggestedFollowupQuestions: string[];
  answerLevel: AnswerLevel;
}

interface AskQuestionApiResponse {
  question_id: string;
  answer: string;
  simple_summary: string;
  related_files: RelatedFileRef[];
  related_terms: string[];
  suggested_followup_questions: string[];
  answer_level: AnswerLevel;
}

export async function askProjectQuestion(
  projectId: string,
  input: {
    question: string;
    answerLevel?: AnswerLevel;
    includeCodeReferences?: boolean;
  },
): Promise<AskQuestionResult> {
  const response = await apiPostJson<AskQuestionApiResponse, Record<string, unknown>>(
    `/projects/${projectId}/ask`,
    {
      question: input.question,
      answer_level: input.answerLevel ?? "beginner",
      include_code_references: input.includeCodeReferences ?? true,
    },
  );

  const data = response.data;
  return {
    questionId: data.question_id,
    answer: data.answer,
    simpleSummary: data.simple_summary,
    relatedFiles: data.related_files ?? [],
    relatedTerms: data.related_terms ?? [],
    suggestedFollowupQuestions: data.suggested_followup_questions ?? [],
    answerLevel: data.answer_level,
  };
}
