"use client";

import type { JobStatus } from "@/lib/api";

const STEPS: { key: JobStatus; label: string }[] = [
  { key: "pending", label: "Uploading" },
  { key: "transcribing", label: "Transcribing" },
  { key: "analyzing_visuals", label: "Reading visuals" },
  { key: "generating_doc", label: "Writing docs" },
  { key: "done", label: "Done" },
];

function stepIndex(status: JobStatus): number {
  return STEPS.findIndex((s) => s.key === status);
}

interface ProgressStepsProps {
  status: JobStatus;
  errorMessage?: string | null;
  onRetry?: () => void;
}

export default function ProgressSteps({ status, errorMessage, onRetry }: ProgressStepsProps) {
  const currentIndex = status === "failed" ? stepIndex("pending") : stepIndex(status);

  return (
    <div className="w-full">
      <div className="flex items-center justify-between">
        {STEPS.map((step, index) => {
          const isComplete = index < currentIndex || status === "done";
          const isCurrent = index === currentIndex && status !== "done";
          return (
            <div key={step.key} className="flex flex-1 flex-col items-center">
              <div
                className={`flex h-9 w-9 items-center justify-center rounded-full text-sm font-semibold
                  ${
                    isComplete
                      ? "bg-indigo-600 text-white"
                      : isCurrent
                      ? "bg-indigo-100 text-indigo-700 ring-2 ring-indigo-500"
                      : "bg-slate-200 text-slate-500"
                  }`}
              >
                {isComplete ? "✓" : index + 1}
              </div>
              <span className="mt-2 text-xs font-medium text-slate-600 text-center">
                {step.label}
              </span>
            </div>
          );
        })}
      </div>

      {status === "failed" && (
        <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4">
          <p className="text-sm font-medium text-red-800">Something went wrong</p>
          {errorMessage && <p className="mt-1 text-sm text-red-700">{errorMessage}</p>}
          {onRetry && (
            <button
              onClick={onRetry}
              className="mt-3 rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700"
            >
              Retry
            </button>
          )}
        </div>
      )}
    </div>
  );
}
