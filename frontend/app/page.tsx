"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import PdfUpload from "@/components/PdfUpload";
import PdfViewer from "@/components/PdfViewer";
import ShippingFields from "@/components/ShippingFields";
import ConfidenceBadge from "@/components/ConfidenceBadge";
import { uploadPdf, type PdfUploadResponse } from "@/lib/api";

export default function HomePage() {
  const [result, setResult] = useState<PdfUploadResponse | null>(null);

  const handleUpload = useCallback(async (file: File) => {
    const response = await uploadPdf(file);
    setResult(response);
  }, []);

  return (
    <div className="space-y-8">
      <section className="space-y-2">
        <h1 className="text-2xl font-bold text-slate-900">
          Upload Shipping PDF
        </h1>
        <p className="text-slate-600">
          Upload a bill of lading or invoice to extract shipping fields,
          calculate a confidence score, and view the highlighted document.
        </p>
      </section>

      <PdfUpload onUpload={handleUpload} disabled={false} />

      {result && (
        <section className="space-y-6">
          <div className="flex flex-wrap items-center gap-3">
            <h2 className="text-xl font-semibold text-slate-900">
              {result.filename}
            </h2>
            <ConfidenceBadge score={result.confidence_score} />
            <Link
              href={`/pdf/${result.id}`}
              className="text-sm font-medium text-blue-600 hover:text-blue-800"
            >
              Open detail view →
            </Link>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
              <h3 className="mb-4 text-lg font-semibold text-slate-800">
                Extracted Shipping Data
              </h3>
              <ShippingFields data={result.shipping_data} />
            </div>

            <PdfViewer pdfId={result.id} title="Highlighted PDF" />
          </div>
        </section>
      )}
    </div>
  );
}
