"use client";

import { useCallback, useEffect, useId, useState } from "react";
import {
  AlertTriangle,
  Copy,
  Download,
  ImageDown,
  Loader2,
  Maximize2,
  Minus,
  Plus,
  RotateCcw,
  X,
} from "lucide-react";
import { toast } from "sonner";

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { slugifyDiagramFilename } from "@/lib/diagram-types";
import {
  downloadPngFromSvg,
  downloadSvgFile,
  renderMermaidDiagram,
} from "@/lib/mermaid-client";
import { cn } from "@/lib/utils";
import type { DiagramItem } from "@/types/project";

interface MermaidDiagramPanelProps {
  diagram: DiagramItem;
  compact?: boolean;
  className?: string;
}

const MIN_ZOOM = 0.5;
const MAX_ZOOM = 2;
const ZOOM_STEP = 0.15;

export function MermaidDiagramPanel({
  diagram,
  compact = false,
  className,
}: MermaidDiagramPanelProps) {
  const reactId = useId();
  const renderKey = `${reactId}-${diagram.id}`;

  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [svg, setSvg] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [zoom, setZoom] = useState(1);
  const [fullscreen, setFullscreen] = useState(false);
  const [downloadingPng, setDownloadingPng] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function render() {
      setStatus("loading");
      setErrorMessage("");
      setSvg("");

      const result = await renderMermaidDiagram(diagram.mermaidCode, renderKey);
      if (cancelled) return;

      if (result.ok) {
        setSvg(result.svg);
        setStatus("ready");
      } else {
        setErrorMessage(result.error);
        setStatus("error");
      }
    }

    render();
    return () => {
      cancelled = true;
    };
  }, [diagram.id, diagram.mermaidCode, renderKey]);

  useEffect(() => {
    if (!fullscreen) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previous;
    };
  }, [fullscreen]);

  const filename = slugifyDiagramFilename(diagram.title || diagram.diagramType);

  const handleCopy = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(diagram.mermaidCode);
      toast.success("Mermaid code copied");
    } catch {
      toast.error("Could not copy code");
    }
  }, [diagram.mermaidCode]);

  const handleDownloadSvg = useCallback(() => {
    if (!svg) return;
    try {
      downloadSvgFile(svg, filename);
      toast.success("SVG downloaded");
    } catch {
      toast.error("Could not download SVG");
    }
  }, [filename, svg]);

  const handleDownloadPng = useCallback(async () => {
    if (!svg) return;
    setDownloadingPng(true);
    try {
      await downloadPngFromSvg(svg, filename);
      toast.success("PNG downloaded");
    } catch {
      toast.error("Could not download PNG");
    } finally {
      setDownloadingPng(false);
    }
  }, [filename, svg]);

  const panel = (
    <div className={cn("space-y-4", className)}>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <h3 className={cn("font-semibold", compact ? "text-sm" : "text-base")}>
            {diagram.title}
          </h3>
          {!diagram.explanation ? (
            <p className="mt-1 text-sm text-muted-foreground">
              Study the diagram, then read the learning section for more context.
            </p>
          ) : null}
        </div>

        <div className="flex flex-wrap gap-1.5 sm:justify-end">
          <Button type="button" variant="outline" size="sm" onClick={handleCopy}>
            <Copy className="size-3.5" />
            <span className="hidden sm:inline">Copy code</span>
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleDownloadSvg}
            disabled={!svg}
          >
            <Download className="size-3.5" />
            <span className="hidden sm:inline">SVG</span>
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleDownloadPng}
            disabled={!svg || downloadingPng}
          >
            {downloadingPng ? (
              <Loader2 className="size-3.5 animate-spin" />
            ) : (
              <ImageDown className="size-3.5" />
            )}
            <span className="hidden sm:inline">PNG</span>
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setFullscreen(true)}
            disabled={status !== "ready"}
          >
            <Maximize2 className="size-3.5" />
            <span className="hidden sm:inline">Expand</span>
          </Button>
        </div>
      </div>

      {status === "loading" ? (
        <div className="rounded-2xl border bg-slate-50 p-6">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="size-4 animate-spin" />
            Rendering diagram…
          </div>
          <Skeleton className="mt-4 h-48 w-full rounded-xl" />
        </div>
      ) : null}

      {status === "error" ? (
        <div className="space-y-3">
          <Alert variant="warning">
            <AlertTriangle className="size-4" />
            <AlertTitle>Could not render this diagram</AlertTitle>
            <AlertDescription>
              The diagram code from analysis may be incomplete. You can still read the
              explanation below and inspect the raw Mermaid code.
              {errorMessage ? (
                <p className="mt-2 font-mono text-xs opacity-80">{errorMessage}</p>
              ) : null}
            </AlertDescription>
          </Alert>
          <RawMermaidCode code={diagram.mermaidCode} defaultOpen />
        </div>
      ) : null}

      {status === "ready" ? (
        <div className="space-y-3">
          <div className="flex items-center justify-end gap-1">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="size-8"
              onClick={() => setZoom((value) => Math.max(MIN_ZOOM, value - ZOOM_STEP))}
              aria-label="Zoom out"
            >
              <Minus className="size-4" />
            </Button>
            <span className="min-w-12 text-center text-xs text-muted-foreground">
              {Math.round(zoom * 100)}%
            </span>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="size-8"
              onClick={() => setZoom((value) => Math.min(MAX_ZOOM, value + ZOOM_STEP))}
              aria-label="Zoom in"
            >
              <Plus className="size-4" />
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="size-8"
              onClick={() => setZoom(1)}
              aria-label="Reset zoom"
            >
              <RotateCcw className="size-4" />
            </Button>
          </div>

          <div className="overflow-x-auto rounded-2xl border border-primary/10 bg-slate-50 p-3 sm:p-5">
            <div
              className="mx-auto min-w-max origin-top transition-transform duration-200"
              style={{ transform: `scale(${zoom})` }}
              dangerouslySetInnerHTML={{ __html: svg }}
            />
          </div>

          <RawMermaidCode code={diagram.mermaidCode} />
        </div>
      ) : null}

      {diagram.explanation ? (
        <div className="rounded-xl border border-primary/10 bg-primary/5 p-4">
          <p className="text-xs font-medium uppercase tracking-wide text-primary">
            What this shows
          </p>
          <p className="mt-2 text-sm leading-7 text-foreground">{diagram.explanation}</p>
        </div>
      ) : null}
    </div>
  );

  return (
    <>
      {panel}
      {fullscreen ? (
        <div className="fixed inset-0 z-[100] flex flex-col bg-background/95 backdrop-blur-sm">
          <div className="flex items-center justify-between border-b px-4 py-3">
            <div className="min-w-0 pr-4">
              <p className="truncate font-semibold">{diagram.title}</p>
              {diagram.explanation ? (
                <p className="truncate text-sm text-muted-foreground">
                  {diagram.explanation}
                </p>
              ) : null}
            </div>
            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={() => setFullscreen(false)}
              aria-label="Close full screen"
            >
              <X className="size-4" />
            </Button>
          </div>
          <div className="flex-1 overflow-auto p-4 sm:p-6">
            <div className="mx-auto max-w-6xl overflow-x-auto rounded-2xl border bg-slate-50 p-4 sm:p-8">
              <div
                className="mx-auto min-w-max"
                dangerouslySetInnerHTML={{ __html: svg }}
              />
            </div>
            {diagram.explanation ? (
              <p className="mx-auto mt-4 max-w-3xl text-sm leading-7 text-muted-foreground">
                {diagram.explanation}
              </p>
            ) : null}
          </div>
        </div>
      ) : null}
    </>
  );
}

function RawMermaidCode({
  code,
  defaultOpen = false,
}: {
  code: string;
  defaultOpen?: boolean;
}) {
  return (
    <Accordion
      type="single"
      collapsible
      defaultValue={defaultOpen ? "raw" : undefined}
    >
      <AccordionItem value="raw" className="border-none">
        <AccordionTrigger className="rounded-xl bg-muted/40 px-4 py-2 text-sm hover:no-underline">
          View raw Mermaid code
        </AccordionTrigger>
        <AccordionContent>
          <div className="overflow-x-auto rounded-xl border bg-slate-950 p-4">
            <pre className="text-xs leading-6 text-emerald-100">
              <code>{code}</code>
            </pre>
          </div>
        </AccordionContent>
      </AccordionItem>
    </Accordion>
  );
}
