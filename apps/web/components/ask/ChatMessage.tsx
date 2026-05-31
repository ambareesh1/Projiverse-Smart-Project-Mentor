import { Bot, FileCode2, User } from "lucide-react";

import type { ChatMessageData } from "@/types/project";
import { cn } from "@/lib/utils";

interface ChatMessageProps {
  message: ChatMessageData;
}

export function ChatMessage({ message }: ChatMessageProps) {
  const isUser = message.role === "user";

  return (
    <div className={cn("flex gap-3", isUser ? "flex-row-reverse" : "flex-row")}>
      <div
        className={cn(
          "flex size-9 shrink-0 items-center justify-center rounded-2xl shadow-sm",
          isUser
            ? "bg-primary text-primary-foreground"
            : "border border-primary/10 bg-white text-primary",
        )}
      >
        {isUser ? <User className="size-4" /> : <Bot className="size-4" />}
      </div>
      <div
        className={cn(
          "max-w-[min(85%,42rem)] rounded-2xl px-4 py-3.5 text-sm leading-7 shadow-sm",
          isUser
            ? "bg-primary text-primary-foreground"
            : "border border-border/70 bg-white text-foreground",
        )}
      >
        <p className="whitespace-pre-wrap">{message.content}</p>
        {message.relatedFiles && message.relatedFiles.length > 0 ? (
          <div className="mt-4 space-y-2 border-t border-border/40 pt-4">
            <p className="text-xs font-medium text-muted-foreground">Related files</p>
            <div className="space-y-1.5">
              {message.relatedFiles.map((file) => (
                <div
                  key={file}
                  className="flex items-center gap-2 rounded-xl border border-border/60 bg-muted/30 px-3 py-2 font-mono text-xs text-foreground"
                >
                  <FileCode2 className="size-3.5 shrink-0 text-primary" />
                  <span className="truncate">{file}</span>
                </div>
              ))}
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
