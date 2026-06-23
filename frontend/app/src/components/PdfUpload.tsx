"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";

const MAX_BYTES = 20 * 1024 * 1024;

interface PdfUploadProps {
  onUpload: (file: File) => Promise<void>;
  disabled?: boolean;
}

export default function PdfUpload({ onUpload, disabled }: PdfUploadProps) {
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  const onDrop = useCallback(
    async (accepted: File[]) => {
      const file = accepted[0];
      if (!file) return;

      setError(null);
      setUploading(true);
      try {
        await onUpload(file);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Upload failed");
      } finally {
        setUploading(false);
      }
    },
    [onUpload],
  );

  const { getRootProps, getInputProps, isDragActive, fileRejections } =
    useDropzone({
      onDrop,
      accept: { "application/pdf": [".pdf"] },
      maxFiles: 1,
      maxSize: MAX_BYTES,
      disabled: disabled || uploading,
    });

  const rejectionMessage = fileRejections[0]?.errors[0]?.message;

  return (
    <div className="space-y-3">
      <div
        {...getRootProps()}
        className={`cursor-pointer rounded-xl border-2 border-dashed p-10 text-center transition-colors ${
          isDragActive
            ? "border-blue-500 bg-blue-50"
            : "border-slate-300 bg-white hover:border-slate-400"
        } ${disabled || uploading ? "cursor-not-allowed opacity-60" : ""}`}
      >
        <input {...getInputProps()} />
        <p className="text-lg font-medium text-slate-800">
          {uploading
            ? "Uploading and parsing…"
            : isDragActive
              ? "Drop the PDF here"
              : "Drag & drop a shipping PDF"}
        </p>
        <p className="mt-2 text-sm text-slate-500">PDF only · max 20 MB</p>
      </div>

      {(error || rejectionMessage) && (
        <p className="text-sm text-red-600">{error ?? rejectionMessage}</p>
      )}
    </div>
  );
}
