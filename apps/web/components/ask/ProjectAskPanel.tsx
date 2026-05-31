"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Loader2, MessageCircleQuestion, Send, Sparkles } from "lucide-react";

import { ChatMessage } from "@/components/ask/ChatMessage";
import { DifficultyToggle } from "@/components/learning/DifficultyToggle";
import { GlossaryPanel } from "@/components/learning/GlossaryPanel";
import { Callout } from "@/components/ui/callout";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Textarea } from "@/components/ui/textarea";
import { SUGGESTED_QUESTIONS } from "@/lib/mock-data";
import { ApiClientError } from "@/lib/api/types";
import { askProjectQuestion } from "@/services/project-qa";
import type { AnswerLevel, ChatMessageData } from "@/types/project";

interface ProjectAskPanelProps {
  projectId: string;
  initialMessages?: ChatMessageData[];
  suggestedQuestions?: string[];
}

export function ProjectAskPanel({
  projectId,
  initialMessages = [],
  suggestedQuestions = SUGGESTED_QUESTIONS,
}: ProjectAskPanelProps) {
  const searchParams = useSearchParams();
  const [question, setQuestion] = useState("");

  useEffect(() => {
    const q = searchParams.get("q");
    if (q) setQuestion(q);
  }, [searchParams]);

  const [level, setLevel] = useState<AnswerLevel>("beginner");
  const [includeCode, setIncludeCode] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessageData[]>(initialMessages);

  async function handleAsk(prompt?: string) {
    const text = (prompt ?? question).trim();
    if (!text) return;

    setError(null);
    setLoading(true);
    setQuestion("");

    const userMessage: ChatMessageData = {
      id: crypto.randomUUID(),
      role: "user",
      content: text,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMessage]);

    try {
      const result = await askProjectQuestion(projectId, {
        question: text,
        answerLevel: level,
        includeCodeReferences: includeCode,
      });

      const assistantMessage: ChatMessageData = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: result.answer,
        timestamp: new Date().toISOString(),
        relatedFiles:
          includeCode && result.relatedFiles.length > 0
            ? result.relatedFiles.map((file) => file.path)
            : undefined,
      };
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err) {
      const message =
        err instanceof ApiClientError
          ? err.message
          : "We could not get an answer right now. Check your connection and try again.";
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="flex min-h-[70vh] flex-col overflow-hidden border-primary/10 bg-white/90 shadow-card">
      <CardHeader className="border-b border-border/60 bg-gradient-to-r from-primary/[0.04] via-white to-highlight/[0.05]">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <CardTitle className="flex items-center gap-2 text-xl">
              <Sparkles className="size-5 text-primary" />
              Ask your mentor
            </CardTitle>
            <p className="mt-1.5 max-w-xl text-sm leading-6 text-muted-foreground">
              Questions are answered using your project explanations, files, and glossary —
              in plain language.
            </p>
          </div>
          <DifficultyToggle value={level} onChange={setLevel} />
        </div>
      </CardHeader>

      <CardContent className="flex flex-1 flex-col gap-0 p-0">
        <ScrollArea className="flex-1 px-4 py-5 sm:px-6">
          <div className="space-y-5">
            {messages.length === 0 ? (
              <Callout variant="info" title="Try asking like this">
                <p>
                  Pick a suggested question below, or type your own. Your mentor will explain
                  using your actual project — not generic textbook answers.
                </p>
              </Callout>
            ) : (
              messages.map((message) => <ChatMessage key={message.id} message={message} />)
            )}
            {loading ? (
              <div className="flex items-center gap-2 rounded-2xl border border-primary/10 bg-primary/[0.03] px-4 py-3 text-sm text-muted-foreground">
                <Loader2 className="size-4 animate-spin text-primary" />
                Reading your project and preparing a clear answer…
              </div>
            ) : null}
          </div>
        </ScrollArea>

        <div className="border-t border-border/60 bg-white/95 p-4 sm:p-6">
          {error ? (
            <Callout variant="tip" title="Could not answer" className="mb-4 border-destructive/20 bg-destructive/5">
              {error}
            </Callout>
          ) : null}

          <div className="mb-3 flex flex-wrap gap-2">
            {suggestedQuestions.slice(0, 4).map((item) => (
              <Button
                key={item}
                type="button"
                variant="outline"
                size="sm"
                className="h-auto rounded-full px-3 py-1.5 text-left text-xs leading-5"
                onClick={() => handleAsk(item)}
                disabled={loading}
              >
                <MessageCircleQuestion className="mr-1 inline size-3 shrink-0" />
                {item}
              </Button>
            ))}
          </div>

          <div className="flex flex-col gap-3 sm:flex-row">
            <Textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Example: How does the frontend talk to the backend?"
              className="min-h-[96px] flex-1 rounded-2xl border-primary/15 bg-white"
              disabled={loading}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  void handleAsk();
                }
              }}
            />
            <div className="flex flex-col gap-2 sm:w-44">
              <label className="flex items-center gap-2 rounded-xl border border-border/70 px-3 py-2 text-xs text-muted-foreground">
                <input
                  type="checkbox"
                  checked={includeCode}
                  onChange={(event) => setIncludeCode(event.target.checked)}
                  className="rounded"
                />
                Show related files
              </label>
              <Button
                className="h-11 w-full rounded-xl"
                onClick={() => handleAsk()}
                disabled={loading || !question.trim()}
              >
                {loading ? <Loader2 className="animate-spin" /> : <Send className="size-4" />}
                Ask mentor
              </Button>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
