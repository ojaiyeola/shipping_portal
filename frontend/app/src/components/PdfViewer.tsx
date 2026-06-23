"use client";

import { useEffect, useState } from "react";
import { fetchHighlightedPdfBlob } from "@/lib/api";

interface PdfViewerProps {
  pdfId: string;
  title?: string;
}

export default function PdfViewer({ pdfId, title }: PdfViewerProps) {
  const [objectUrl, setObjectUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let url: string | null = null;
    let cancelled = false;

    async function load() {
      setLoading(true);
      setError(null);
      try {
        const blob = await fetchHighlightedPdfBlob(pdfId);
        if (cancelled) return;
        url = URL.createObjectURL(blob);
        setObjectUrl(url);
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : "Failed to load PDF",
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();

    return () => {
      cancelled = true;
      if (url) URL.revokeObjectURL(url);
    };
  }, [pdfId]);

  if (loading) {
    return (
      <div className="flex h-[70vh] items-center justify-center rounded-xl border border-slate-200 bg-slate-50">
        <p className="text-slate-500">Loading highlighted PDF…</p>
      </div>
    );
  }

  if (error || !objectUrl) {
    return (
      <div className="flex h-[70vh] items-center justify-center rounded-xl border border-red-200 bg-red-50">
        <p className="text-red-600">{error ?? "PDF unavailable"}</p>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      {title && (
        <div className="border-b border-slate-200 px-4 py-3">
          <h3 className="font-medium text-slate-800">{title}</h3>
        </div>
      )}
      <iframe
        src={objectUrl}
        title={title ?? "Highlighted PDF"}
        className="h-[70vh] w-full"
      />
    </div>
  );
}
