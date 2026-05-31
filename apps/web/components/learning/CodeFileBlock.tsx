import { FileCode2 } from "lucide-react";

import { cn } from "@/lib/utils";

interface CodeFileBlockProps {
  path: string;
  snippet?: string;
  language?: string;
  className?: string;
}

export function CodeFileBlock({ path, snippet, language, className }: CodeFileBlockProps) {
  return (
    <div
      className={cn(
        "overflow-hidden rounded-2xl border border-border/80 bg-slate-950 text-slate-100 shadow-sm",
        className,
      )}
    >
      <div className="flex items-center gap-2 border-b border-white/10 bg-slate-900/90 px-4 py-2.5">
        <FileCode2 className="size-3.5 shrink-0 text-primary-foreground/80" />
        <span className="truncate font-mono text-xs text-slate-300">{path}</span>
        {language ? (
          <span className="ml-auto rounded-md bg-white/10 px-2 py-0.5 text-[10px] uppercase tracking-wide text-slate-400">
            {language}
          </span>
        ) : null}
      </div>
      {snippet ? (
        <pre className="overflow-x-auto p-4 font-mono text-xs leading-6 text-slate-200">
          <code>{snippet}</code>
        </pre>
      ) : (
        <div className="px-4 py-3 text-xs text-slate-500">Referenced in your project files</div>
      )}
    </div>
  );
}

interface CodeFileListProps {
  paths: string[];
  className?: string;
}

export function CodeFileList({ paths, className }: CodeFileListProps) {
  if (paths.length === 0) return null;

  return (
    <div className={cn("space-y-3", className)}>
      <p className="text-sm font-medium text-foreground">Related files in your project</p>
      <div className="space-y-2">
        {paths.map((path) => (
          <CodeFileBlock key={path} path={path} />
        ))}
      </div>
    </div>
  );
}
