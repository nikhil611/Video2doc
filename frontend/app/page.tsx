"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import UploadZone from "@/components/UploadZone";
import ProgressSteps from "@/components/ProgressSteps";
import DocViewer from "@/components/DocViewer";
import { uploadVideo, getJobStatus, getDocument, retryJob, type JobStatus } from "@/lib/api";

const MAX_UPLOAD_MB = Number(process.env.NEXT_PUBLIC_MAX_UPLOAD_MB || 300);
const MAX_VIDEO_MINUTES = Number(process.env.NEXT_PUBLIC_MAX_VIDEO_MINUTES || 10);
const POLL_INTERVAL_MS = 3000;

type Stage = "idle" | "processing" | "done";

export default function HomePage() {
  const [stage, setStage] = useState<Stage>("idle");
  const [jobId, setJobId] = useState<string | null>(null);
  const [status, setStatus] = useState<JobStatus>("pending");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [projectName, setProjectName] = useState<string | null>(null);
  const [markdownContent, setMarkdownContent] = useState<string>("");
  const [uploadError, setUploadError] = useState<string | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  const pollStatus = useCallback((id: string) => {
    stopPolling();
    pollRef.current = setInterval(async () => {
      try {
        const result = await getJobStatus(id);
        setStatus(result.status);
        setErrorMessage(result.error_message);

        if (result.status === "done") {
          stopPolling();
          const doc = await getDocument(id);
          setProjectName(doc.project_name);
          setMarkdownContent(doc.markdown_content);
          setStage("done");
        } else if (result.status === "failed") {
          stopPolling();
        }
      } catch (err) {
        stopPolling();
        setErrorMessage(err instanceof Error ? err.message : "Failed to check job status.");
      }
    }, POLL_INTERVAL_MS);
  }, [stopPolling]);

  useEffect(() => stopPolling, [stopPolling]);

  const handleFileSelected = async (file: File) => {
    setUploadError(null);
    setStage("processing");
    setStatus("pending");
    setErrorMessage(null);

    try {
      const result = await uploadVideo(file);
      setJobId(result.job_id);
      setStatus(result.status);
      pollStatus(result.job_id);
    } catch (err) {
      setStage("idle");
      setUploadError(err instanceof Error ? err.message : "Upload failed.");
    }
  };

  const handleRetry = async () => {
    if (!jobId) return;
    try {
      const result = await retryJob(jobId);
      setStatus(result.status);
      setErrorMessage(null);
      pollStatus(jobId);
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Retry failed.");
    }
  };

  const handleStartOver = () => {
    stopPolling();
    setStage("idle");
    setJobId(null);
    setStatus("pending");
    setErrorMessage(null);
    setProjectName(null);
    setMarkdownContent("");
    setUploadError(null);
  };

  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-8 px-6 py-16">
      <header className="text-center">
        <h1 className="text-3xl font-bold text-slate-900">Video2Docs</h1>
        <p className="mt-2 text-slate-600">
          Upload a demo video and get clean, beginner-friendly documentation — automatically.
        </p>
      </header>

      {stage === "idle" && (
        <>
          <UploadZone
            onFileSelected={handleFileSelected}
            maxUploadMb={MAX_UPLOAD_MB}
            maxVideoMinutes={MAX_VIDEO_MINUTES}
          />
          {uploadError && (
            <p className="text-center text-sm font-medium text-red-600">{uploadError}</p>
          )}
        </>
      )}

      {stage === "processing" && (
        <ProgressSteps status={status} errorMessage={errorMessage} onRetry={handleRetry} />
      )}

      {stage === "done" && (
        <>
          <DocViewer projectName={projectName} markdownContent={markdownContent} />
          <button
            onClick={handleStartOver}
            className="mx-auto rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Document another video
          </button>
        </>
      )}
    </main>
  );
}
