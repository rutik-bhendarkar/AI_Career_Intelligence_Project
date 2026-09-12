"use client";

import { useRef, useState } from "react";
import { Button } from "./button";

const MAX_BYTES = 5 * 1024 * 1024;
const EXTENSIONS = ["pdf", "docx", "txt"];

export function FileUpload({ accept = ".pdf,.docx,.txt", onFileChange }: { accept?: string; onFileChange?: (file: File, onProgress: (percent: number) => void) => Promise<void> | void }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [fileName, setFileName] = useState<string>();
  const [error, setError] = useState<string>();
  const [progress, setProgress] = useState<number>();
  const [dragging, setDragging] = useState(false);

  async function select(file: File) {
    const extension = file.name.split(".").pop()?.toLowerCase();
    if (!extension || !EXTENSIONS.includes(extension)) {
      setError("Choose a PDF, DOCX, or TXT file.");
      return;
    }
    if (file.size === 0) {
      setError("The selected file is empty.");
      return;
    }
    if (file.size > MAX_BYTES) {
      setError("Resume files must be 5 MB or smaller.");
      return;
    }

    setFileName(file.name);
    setError(undefined);
    setProgress(0);

    try {
      await onFileChange?.(file, setProgress);
      setProgress(100);
    } catch (reason) {
      setProgress(undefined);
      setError(reason instanceof Error ? reason.message : "Upload failed. Please retry.");
    }
  }

  return (
    <div
      className={`upload-dropzone ${dragging ? "is-dragging" : ""}`}
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        const file = event.dataTransfer.files[0];
        if (file) void select(file);
      }}
    >
      <div className="upload-icon" aria-hidden="true">↥</div>
      <p className="upload-title">Drag &amp; drop your resume here</p>
      <p className="upload-subtitle">(PDF, DOCX)</p>
      <input
        ref={inputRef}
        className="sr-only"
        type="file"
        accept={accept}
        onChange={(event) => {
          const file = event.target.files?.[0];
          if (file) void select(file);
          event.currentTarget.value = "";
        }}
      />
      <Button
        type="button"
        variant="secondary"
        className="mt-4"
        onClick={() => inputRef.current?.click()}
        disabled={progress !== undefined && progress < 100}
      >
        Upload Resume
      </Button>
      {fileName && <p className="mt-3 text-sm text-muted">Selected: {fileName}</p>}
      {progress !== undefined && (
        <p className="mt-2 text-sm text-muted" role="status">
          {progress < 100 ? `Uploading ${progress}%` : "Upload complete"}
        </p>
      )}
      {error && (
        <p className="mt-3 text-sm text-danger" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

