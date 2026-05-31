"use client";

import Link from "next/link";
import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  MessageCircleQuestion,
  Mic,
  RefreshCw,
  Sparkles,
} from "lucide-react";

import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LearnPageSkeleton } from "@/components/common/LoadingSkeleton";
import { Callout } from "@/components/ui/callout";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { useProjectViva } from "@/hooks/use-project-viva";
import {
  loadPracticedQuestionKeys,
  togglePracticedQuestion,
} from "@/lib/viva-progress";
import {
  difficultyVariant,
  VIVA_CATEGORY_LABELS,
  VIVA_DIFFICULTY_LABELS,
  VIVA_VIEW_MODES,
  type VivaViewMode,
} from "@/lib/viva-categories";
import { cn } from "@/lib/utils";
import type { VivaCategory, VivaQuestion } from "@/services/viva";
import { useEffect, useMemo, useState } from "react";

interface ProjectVivaViewProps {
  projectId: string;
}

interface VivaQuestionCardProps {
  projectId: string;
  question: VivaQuestion;
  showAnswer: boolean;
  onToggleAnswer: () => void;
  practiced: boolean;
  onTogglePracticed: (next: boolean) => void;
  compact?: boolean;
}

function buildAskUrl(projectId: string, prompt: string): string {
  return `/projects/${projectId}/ask?${new URLSearchParams({ q: prompt }).toString()}`;
}

export function VivaQuestionCard({
  projectId,
  question,
  showAnswer,
  onToggleAnswer,
  practiced,
  onTogglePracticed,
  compact = false,
}: VivaQuestionCardProps) {
  const simplerPrompt = `Explain this viva answer in simpler words: "${question.question}"`;
  const followUp =
    question.follow_up_questions[0] ??
    `What follow-up might an examiner ask about: "${question.question}"?`;

  return (
    <Card
      className={cn(
        "border-primary/10 shadow-card transition-colors",
        practiced && "border-emerald-200 bg-emerald-50/40",
      )}
    >
      <CardHeader className={cn("space-y-3", compact && "pb-3")}>
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="outline">{VIVA_CATEGORY_LABELS[question.category]}</Badge>
              <Badge variant={difficultyVariant(question.difficulty)}>
                {VIVA_DIFFICULTY_LABELS[question.difficulty]}
              </Badge>
              {practiced ? (
                <Badge variant="secondary" className="gap-1 text-emerald-700">
                  <CheckCircle2 className="size-3" />
                  Practiced
                </Badge>
              ) : null}
            </div>
            <CardTitle className="text-lg leading-snug">{question.question}</CardTitle>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {showAnswer ? (
          <div className="space-y-4">
            <Callout variant="simple" title="Suggested answer">
              {question.suggested_answer}
            </Callout>
            <Callout variant="tip" title="Common mistake">
              {question.common_mistakes}
            </Callout>
            <Callout variant="viva" title="Confidence tip">
              {question.confidence_tip}
            </Callout>
            {question.follow_up_questions.length > 0 ? (
              <Callout variant="info" title="Possible follow-ups">
                <ul>
                  {question.follow_up_questions.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </Callout>
            ) : null}
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">
            Try answering out loud first — then reveal the suggested answer.
          </p>
        )}

        <div className="flex flex-wrap gap-2">
          <Button type="button" size="sm" onClick={onToggleAnswer}>
            {showAnswer ? "Hide answer" : "Show answer"}
          </Button>
          <Button asChild variant="outline" size="sm">
            <Link href={buildAskUrl(projectId, simplerPrompt)}>
              <Sparkles className="size-3.5" />
              Explain simpler
            </Link>
          </Button>
          <Button asChild variant="outline" size="sm">
            <Link href={buildAskUrl(projectId, followUp)}>
              <MessageCircleQuestion className="size-3.5" />
              Ask follow-up
            </Link>
          </Button>
          <Button type="button" variant="outline" size="sm" disabled title="Voice answer practice coming soon">
            <Mic className="size-3.5" />
            Voice answer
          </Button>
          <Button
            type="button"
            size="sm"
            variant={practiced ? "secondary" : "default"}
            onClick={() => onTogglePracticed(!practiced)}
          >
            {practiced ? "Mark unpracticed" : "Mark practiced"}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

export function ProjectVivaView({ projectId }: ProjectVivaViewProps) {
  const { viva, isLoading, isError, refetch, regenerate, isRegenerating } =
    useProjectViva(projectId);

  const [mode, setMode] = useState<VivaViewMode>("flashcard");
  const [activeCategory, setActiveCategory] = useState<VivaCategory | "all">("all");
  const [flashIndex, setFlashIndex] = useState(0);
  const [showAnswer, setShowAnswer] = useState(false);
  const [revealedKeys, setRevealedKeys] = useState<Set<string>>(new Set());
  const [practiced, setPracticed] = useState<Set<string>>(new Set());

  useEffect(() => {
    setPracticed(loadPracticedQuestionKeys(projectId));
  }, [projectId]);

  const filteredQuestions = useMemo(() => {
    if (!viva) return [];
    if (activeCategory === "all") return viva.questions;
    return viva.questions.filter((q) => q.category === activeCategory);
  }, [viva, activeCategory]);

  const practiceQuestions = useMemo(() => {
    const copy = [...filteredQuestions];
    for (let i = copy.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }, [filteredQuestions, mode]);

  const activeList = mode === "practice" ? practiceQuestions : filteredQuestions;
  const currentQuestion = activeList[flashIndex];

  const practicedCount = useMemo(
    () => filteredQuestions.filter((q) => practiced.has(q.question_key)).length,
    [filteredQuestions, practiced],
  );

  const progressPercent =
    filteredQuestions.length > 0
      ? Math.round((practicedCount / filteredQuestions.length) * 100)
      : 0;

  useEffect(() => {
    setFlashIndex(0);
    setShowAnswer(false);
    setRevealedKeys(new Set());
  }, [mode, activeCategory, viva?.id]);

  function handleTogglePracticed(questionKey: string, next: boolean) {
    setPracticed(togglePracticedQuestion(projectId, questionKey, next));
  }

  function isQuestionRevealed(questionKey: string) {
    return revealedKeys.has(questionKey) || showAnswer;
  }

  function toggleQuestionReveal(questionKey: string) {
    if (mode === "flashcard") {
      setShowAnswer((prev) => !prev);
      return;
    }
    setRevealedKeys((prev) => {
      const next = new Set(prev);
      if (next.has(questionKey)) next.delete(questionKey);
      else next.add(questionKey);
      return next;
    });
  }

  if (isLoading) return <LearnPageSkeleton />;
  if (isError || !viva) {
    return (
      <ErrorState
        title="Could not load viva prep"
        description="We could not fetch viva questions for this project."
        onRetry={() => refetch()}
      />
    );
  }

  if (viva.total_questions === 0) {
    return (
      <EmptyState
        icon={MessageCircleQuestion}
        title="No viva questions yet"
        description="Generate viva preparation from your latest project analysis."
        action={
          <Button onClick={() => regenerate()} disabled={isRegenerating}>
            {isRegenerating ? "Generating..." : "Generate viva prep"}
          </Button>
        }
      />
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 pb-10">
      <Card className="overflow-hidden border-primary/10 bg-gradient-to-br from-primary/5 via-white to-highlight/10 shadow-card">
        <CardContent className="space-y-5 p-6 sm:p-8">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <Badge variant="highlight" className="gap-1">
                <Sparkles className="size-3" />
                Viva preparation
              </Badge>
              <h1 className="mt-3 text-2xl font-bold tracking-tight sm:text-3xl">{viva.title}</h1>
              <p className="mt-2 max-w-2xl text-sm leading-7 text-muted-foreground sm:text-base">
                {viva.introduction}
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => regenerate()}
              disabled={isRegenerating}
            >
              <RefreshCw className={cn("size-3.5", isRegenerating && "animate-spin")} />
              Regenerate
            </Button>
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between text-sm">
              <span className="font-medium">Practice progress</span>
              <span className="text-muted-foreground">
                {practicedCount}/{filteredQuestions.length} practiced
              </span>
            </div>
            <Progress value={progressPercent} className="h-2" />
          </div>
        </CardContent>
      </Card>

      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap gap-2">
          {VIVA_VIEW_MODES.map((item) => (
            <Button
              key={item.id}
              type="button"
              size="sm"
              variant={mode === item.id ? "default" : "outline"}
              onClick={() => setMode(item.id)}
            >
              {item.label}
            </Button>
          ))}
        </div>
        <p className="text-xs text-muted-foreground">
          {VIVA_VIEW_MODES.find((m) => m.id === mode)?.description}
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          size="sm"
          variant={activeCategory === "all" ? "default" : "outline"}
          onClick={() => setActiveCategory("all")}
        >
          All
        </Button>
        {viva.categories.map((category) => (
          <Button
            key={category}
            type="button"
            size="sm"
            variant={activeCategory === category ? "default" : "outline"}
            onClick={() => setActiveCategory(category)}
          >
            {VIVA_CATEGORY_LABELS[category]}
          </Button>
        ))}
      </div>

      {mode === "flashcard" && currentQuestion ? (
        <div className="space-y-4">
          <div className="flex items-center justify-between text-sm text-muted-foreground">
            <span>
              Card {flashIndex + 1} of {activeList.length}
            </span>
            <div className="flex gap-2">
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={flashIndex === 0}
                onClick={() => {
                  setFlashIndex((i) => i - 1);
                  setShowAnswer(false);
                }}
              >
                <ChevronLeft className="size-4" />
                Previous
              </Button>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={flashIndex >= activeList.length - 1}
                onClick={() => {
                  setFlashIndex((i) => i + 1);
                  setShowAnswer(false);
                }}
              >
                Next
                <ChevronRight className="size-4" />
              </Button>
            </div>
          </div>
          <VivaQuestionCard
            projectId={projectId}
            question={currentQuestion}
            showAnswer={showAnswer}
            onToggleAnswer={() => setShowAnswer((prev) => !prev)}
            practiced={practiced.has(currentQuestion.question_key)}
            onTogglePracticed={(next) =>
              handleTogglePracticed(currentQuestion.question_key, next)
            }
          />
        </div>
      ) : null}

      {mode === "list" ? (
        <div className="space-y-4">
          {activeList.map((question) => (
            <VivaQuestionCard
              key={question.question_key}
              projectId={projectId}
              question={question}
              showAnswer={isQuestionRevealed(question.question_key)}
              onToggleAnswer={() => toggleQuestionReveal(question.question_key)}
              practiced={practiced.has(question.question_key)}
              onTogglePracticed={(next) => handleTogglePracticed(question.question_key, next)}
              compact
            />
          ))}
        </div>
      ) : null}

      {mode === "practice" && currentQuestion ? (
        <div className="space-y-4">
          <Card className="border-dashed border-primary/20 bg-primary/5">
            <CardContent className="p-4 text-sm text-muted-foreground">
              Practice mode shuffles questions. Answer aloud, then reveal and compare with the
              suggested response.
            </CardContent>
          </Card>
          <div className="flex items-center justify-between text-sm text-muted-foreground">
            <span>
              Question {flashIndex + 1} of {activeList.length}
            </span>
            <div className="flex gap-2">
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={flashIndex >= activeList.length - 1}
                onClick={() => {
                  setFlashIndex((i) => Math.min(i + 1, activeList.length - 1));
                  setShowAnswer(false);
                }}
              >
                Next question
                <ChevronRight className="size-4" />
              </Button>
            </div>
          </div>
          <VivaQuestionCard
            projectId={projectId}
            question={currentQuestion}
            showAnswer={showAnswer}
            onToggleAnswer={() => setShowAnswer((prev) => !prev)}
            practiced={practiced.has(currentQuestion.question_key)}
            onTogglePracticed={(next) =>
              handleTogglePracticed(currentQuestion.question_key, next)
            }
          />
        </div>
      ) : null}

      {activeList.length === 0 ? (
        <EmptyState
          icon={MessageCircleQuestion}
          title="No questions in this category"
          description="Try another category filter."
        />
      ) : null}
    </div>
  );
}
