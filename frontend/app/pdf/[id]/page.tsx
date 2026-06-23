"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import PdfViewer from "@/components/PdfViewer";
import ShippingFields from "@/components/ShippingFields";
import ConfidenceBadge from "@/components/ConfidenceBadge";
import { getPdf } from "@/lib/api";

export default function PdfDetailPage() {
  const params = useParams<{ id: string }>();
  const pdfId = params.id;

  const { data, isLoading, error } = useQuery({
    queryKey: ["pdf", pdfId],
    queryFn: () => getPdf(pdfId),
    enabled: Boolean(pdfId),
  });

  if (isLoading) {
    return (
      <p className="text-slate-500">Loading document…</p>
    );
  }

  if (error || !data) {
    return (
      <div className="space-y-4">
        <p className="text-red-600">
          {error instanceof Error ? error.message : "PDF not found"}
        </p>
        <Link href="/" className="text-blue-600 hover:text-blue-800">
          ← Back to upload
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <Link
          href="/"
          className="text-sm text-slate-500 hover:text-slate-700"
        >
          ← Upload
        </Link>
        <h1 className="text-2xl font-bold text-slate-900">{data.filename}</h1>
        <ConfidenceBadge score={data.confidence_score} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-lg font-semibold text-slate-800">
            Shipping Data
          </h2>
          <ShippingFields data={data.shipping_data} />
        </div>

        <PdfViewer pdfId={data.id} title="Highlighted PDF" />
      </div>
    </div>
  );
}
