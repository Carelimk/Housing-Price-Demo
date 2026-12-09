import type {
  CompareResponse,
  Estimate,
  HistoryResponse,
  HouseFeatures,
  ModelInfo,
} from "@/types";

const API_BASE = (
  process.env.ESTIMATOR_API_URL ?? "http://127.0.0.1:8001"
).replace(/\/$/, "");

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      cache: "no-store",
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
    });
  } catch {
    throw new ApiError(503, "The estimator service is unavailable.");
  }

  if (!response.ok) {
    let detail = "The request failed.";
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") {
        detail = body.detail;
      }
    } catch {
      // Keep the generic message for non-JSON responses.
    }
    throw new ApiError(response.status, detail);
  }

  return (await response.json()) as T;
}

export function getModelInfo(): Promise<ModelInfo> {
  return request<ModelInfo>("/api/v1/model-info");
}

export function getHistory(page = 1, pageSize = 10): Promise<HistoryResponse> {
  const offset = Math.max(0, page - 1) * pageSize;
  return request<HistoryResponse>(
    `/api/v1/estimates?limit=${pageSize}&offset=${offset}`,
  );
}

export function getComparison(ids: string[]): Promise<CompareResponse> {
  return request<CompareResponse>("/api/v1/estimates/compare", {
    method: "POST",
    body: JSON.stringify({ ids }),
  });
}

export function createEstimate(input: {
  label: string | null;
  house: HouseFeatures;
}): Promise<Estimate> {
  return request<Estimate>("/api/v1/estimates", {
    method: "POST",
    body: JSON.stringify(input),
  });
}
