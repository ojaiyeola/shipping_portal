const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface LineItem {
  quantity?: number | null;
  description?: string | null;
  value?: number | null;
  hts_code?: string | null;
}

export interface ShippingDocument {
  bill_of_lading_number?: string | null;
  invoice_number?: string | null;
  shipper_name?: string | null;
  shipper_address?: string | null;
  consignee_name?: string | null;
  consignee_address?: string | null;
  line_items?: LineItem[];
  total_value_of_goods?: number | null;
}

export interface PdfSummary {
  id: string;
  filename: string;
  confidence_score: number;
}

export interface PdfUploadResponse {
  id: string;
  filename: string;
  confidence_score: number;
  shipping_data: ShippingDocument;
  highlighted_pdf_url: string;
}

export type PdfDetailResponse = PdfUploadResponse;

export interface ConfidenceScoreResponse {
  confidence_score: number;
}

class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") {
        message = body.detail;
      }
    } catch {
      // ignore JSON parse errors
    }
    throw new ApiError(message, response.status);
  }
  return response.json() as Promise<T>;
}

export function highlightedPdfUrl(id: string): string {
  return `${API_BASE}/pdf/${id}/highlighted_pdf`;
}

export async function uploadPdf(file: File): Promise<PdfUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE}/pdf`, {
    method: "POST",
    body: formData,
  });

  return handleResponse<PdfUploadResponse>(response);
}

export async function listPdfs(): Promise<PdfSummary[]> {
  const response = await fetch(`${API_BASE}/pdf`, { cache: "no-store" });
  return handleResponse<PdfSummary[]>(response);
}

export async function getPdf(id: string): Promise<PdfDetailResponse> {
  const response = await fetch(`${API_BASE}/pdf/${id}`, { cache: "no-store" });
  return handleResponse<PdfDetailResponse>(response);
}

export async function getConfidenceScore(
  id: string,
): Promise<ConfidenceScoreResponse> {
  const response = await fetch(`${API_BASE}/pdf/${id}/confidence_score`, {
    cache: "no-store",
  });
  return handleResponse<ConfidenceScoreResponse>(response);
}

export async function fetchHighlightedPdfBlob(id: string): Promise<Blob> {
  const response = await fetch(highlightedPdfUrl(id));
  if (!response.ok) {
    throw new ApiError("Failed to load highlighted PDF", response.status);
  }
  return response.blob();
}

export { API_BASE, ApiError };
