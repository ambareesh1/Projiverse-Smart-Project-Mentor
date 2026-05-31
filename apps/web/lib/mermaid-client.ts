"use client";

let mermaidReady: Promise<typeof import("mermaid").default> | null = null;

async function getMermaid() {
  if (!mermaidReady) {
    mermaidReady = import("mermaid").then((mod) => {
      mod.default.initialize({
        startOnLoad: false,
        theme: "neutral",
        securityLevel: "loose",
        fontFamily: "ui-sans-serif, system-ui, sans-serif",
        flowchart: { htmlLabels: true, curve: "basis" },
      });
      return mod.default;
    });
  }
  return mermaidReady;
}

export type MermaidRenderResult =
  | { ok: true; svg: string }
  | { ok: false; error: string };

export async function renderMermaidDiagram(
  code: string,
  renderId: string,
): Promise<MermaidRenderResult> {
  const trimmed = code.trim();
  if (!trimmed) {
    return { ok: false, error: "Diagram code is empty." };
  }

  try {
    const mermaid = await getMermaid();
    await mermaid.parse(trimmed);
    const { svg } = await mermaid.render(
      `projiverse-${renderId.replace(/[^a-zA-Z0-9_-]/g, "-")}`,
      trimmed,
    );
    return { ok: true, svg };
  } catch (error) {
    const message =
      error instanceof Error ? error.message : "Could not render this diagram.";
    return { ok: false, error: message };
  }
}

export function downloadSvgFile(svg: string, filename: string) {
  const blob = new Blob([svg], { type: "image/svg+xml;charset=utf-8" });
  triggerDownload(blob, `${filename}.svg`);
}

export async function downloadPngFromSvg(svg: string, filename: string) {
  const parser = new DOMParser();
  const doc = parser.parseFromString(svg, "image/svg+xml");
  const svgEl = doc.querySelector("svg");
  if (!svgEl) {
    throw new Error("SVG output is missing.");
  }

  let width = 1200;
  let height = 800;
  const viewBox = svgEl.getAttribute("viewBox");
  if (viewBox) {
    const parts = viewBox.split(/\s+/).map(Number);
    if (parts.length === 4 && parts.every((n) => !Number.isNaN(n))) {
      width = Math.ceil(parts[2]);
      height = Math.ceil(parts[3]);
    }
  } else {
    width = Number(svgEl.getAttribute("width")) || width;
    height = Number(svgEl.getAttribute("height")) || height;
  }

  const scale = 2;
  const canvas = document.createElement("canvas");
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Canvas is not supported.");

  ctx.scale(scale, scale);
  ctx.fillStyle = "#f8fafc";
  ctx.fillRect(0, 0, width, height);

  const blob = new Blob([svg], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);

  await new Promise<void>((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      ctx.drawImage(img, 0, 0, width, height);
      URL.revokeObjectURL(url);
      resolve();
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error("Could not convert diagram to PNG."));
    };
    img.src = url;
  });

  canvas.toBlob((pngBlob) => {
    if (!pngBlob) return;
    triggerDownload(pngBlob, `${filename}.png`);
  }, "image/png");
}

function triggerDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}
