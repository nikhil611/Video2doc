"use client";

import { useState } from "react";
import ReactMarkdown from "react-markdown";

interface DocViewerProps {
  projectName: string | null;
  markdownContent: string;
}

function safeFilename(projectName: string | null): string {
  const trimmed = (projectName || "documentation").trim().replace(/[^a-z0-9-_]+/gi, "-");
  return trimmed || "documentation";
}

function triggerDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export default function DocViewer({ projectName, markdownContent }: DocViewerProps) {
  const [copied, setCopied] = useState(false);
  const [exporting, setExporting] = useState<"pdf" | "docx" | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(markdownContent);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadPdf = async () => {
    setExportError(null);
    setExporting("pdf");
    try {
      const { markdownToPdfBlob } = await import("@/lib/exportPdf");
      const blob = markdownToPdfBlob(markdownContent, projectName || "Documentation");
      triggerDownload(blob, `${safeFilename(projectName)}.pdf`);
    } catch (err) {
      setExportError(err instanceof Error ? err.message : "Could not generate PDF.");
    } finally {
      setExporting(null);
    }
  };

  const handleDownloadDocx = async () => {
    setExportError(null);
    setExporting("docx");
    try {
      const { markdownToDocxBlob } = await import("@/lib/exportDocx");
      const blob = await markdownToDocxBlob(markdownContent);
      triggerDownload(blob, `${safeFilename(projectName)}.docx`);
    } catch (err) {
      setExportError(err instanceof Error ? err.message : "Could not generate Word document.");
    } finally {
      setExporting(null);
    }
  };

  return (
    <div className="w-full">
      <div className="mb-4 flex flex-wrap items-center justify-end gap-3">
        <button
          onClick={handleCopy}
          className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          {copied ? "Copied!" : "Copy"}
        </button>
        <button
          onClick={handleDownloadPdf}
          disabled={exporting !== null}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
        >
          {exporting === "pdf" ? "Preparing PDF…" : "Download PDF"}
        </button>
        <button
          onClick={handleDownloadDocx}
          disabled={exporting !== null}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
        >
          {exporting === "docx" ? "Preparing Word doc…" : "Download Word"}
        </button>
      </div>
      {exportError && <p className="mb-3 text-right text-sm font-medium text-red-600">{exportError}</p>}
      <div className="prose prose-slate max-w-none rounded-2xl border border-slate-200 bg-white p-8">
        <ReactMarkdown>{markdownContent}</ReactMarkdown>
      </div>
    </div>
  );
}
