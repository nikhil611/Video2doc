"use client";

import { useCallback, useRef, useState } from "react";

interface UploadZoneProps {
  onFileSelected: (file: File) => void;
  maxUploadMb: number;
  maxVideoMinutes: number;
  disabled?: boolean;
}

export default function UploadZone({
  onFileSelected,
  maxUploadMb,
  maxVideoMinutes,
  disabled,
}: UploadZoneProps) {
  const [isDragOver, setIsDragOver] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFiles = useCallback(
    (files: FileList | null) => {
      if (!files || files.length === 0) return;
      onFileSelected(files[0]);
    },
    [onFileSelected]
  );

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        if (!disabled) setIsDragOver(true);
      }}
      onDragLeave={() => setIsDragOver(false)}
      onDrop={(e) => {
        e.preventDefault();
        setIsDragOver(false);
        if (!disabled) handleFiles(e.dataTransfer.files);
      }}
      onClick={() => !disabled && inputRef.current?.click()}
      className={`flex flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed
        px-8 py-16 text-center transition-colors cursor-pointer
        ${isDragOver ? "border-indigo-500 bg-indigo-50" : "border-slate-300 bg-white"}
        ${disabled ? "opacity-50 cursor-not-allowed" : "hover:border-indigo-400 hover:bg-slate-50"}`}
    >
      <input
        ref={inputRef}
        type="file"
        accept="video/*"
        className="hidden"
        disabled={disabled}
        onChange={(e) => handleFiles(e.target.files)}
      />
      <div className="text-4xl">🎬</div>
      <p className="text-lg font-medium text-slate-700">
        Drag and drop your demo video, or click to browse
      </p>
      <p className="text-sm text-slate-500">
        Max {maxUploadMb}MB · Max {maxVideoMinutes} minutes · MP4, MOV, WEBM, MKV, AVI
      </p>
    </div>
  );
}
