import { queryToSearchParams } from "@/lib/market-query";
import type {
  MarketFilterOptions,
  MarketModelInfo,
  MarketOverview,
  MarketProperty,
  MarketQuery,
  PagedProperties,
  StatisticsResponse,
  WhatIfInput,
  WhatIfResult,
} from "@/types/market";

export const MARKET_API_BASE = (
  process.env.MARKET_API_URL ?? "http://127.0.0.1:8080"
).replace(/\/$/, "");

export class MarketApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "MarketApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${MARKET_API_BASE}${path}`, {
      ...init,
      cache: "no-store",
      headers: {
        Accept: "application/json",
        ...(init?.body ? { "Content-Type": "application/json" } : {}),
      },
    });
  } catch {
    throw new MarketApiError(503, "The market analysis service is unavailable.");
  }

  if (!response.ok) {
    let detail = "The market analysis request failed.";
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      // Keep the generic message.
    }
    throw new MarketApiError(response.status, detail);
  }
  return (await response.json()) as T;
}

export function getMarketFilters(): Promise<MarketFilterOptions> {
  return request<MarketFilterOptions>("/api/v1/market/filters");
}

export function getMarketOverview(query: MarketQuery): Promise<MarketOverview> {
  const params = queryToSearchParams(query);
  ["sort", "direction", "page", "size"].forEach((key) => params.delete(key));
  return request<MarketOverview>(`/api/v1/market/overview?${params.toString()}`);
}

export function getMarketStatistics(
  groupBy: string,
  query: MarketQuery,
): Promise<StatisticsResponse> {
  const params = queryToSearchParams(query);
  ["sort", "direction", "page", "size"].forEach((key) => params.delete(key));
  params.set("group_by", groupBy);
  return request<StatisticsResponse>(
    `/api/v1/market/statistics?${params.toString()}`,
  );
}

export function getMarketProperties(query: MarketQuery): Promise<PagedProperties> {
  const params = queryToSearchParams(query);
  return request<PagedProperties>(`/api/v1/market/properties?${params.toString()}`);
}

export function getMarketModelInfo(): Promise<MarketModelInfo> {
  return request<MarketModelInfo>("/api/v1/market/model-info");
}

export function runWhatIf(input: WhatIfInput): Promise<WhatIfResult> {
  return request<WhatIfResult>("/api/v1/market/what-if", {
    method: "POST",
    body: JSON.stringify({
      baseline_id: input.baselineId,
      house: {
        square_footage: input.house.squareFootage,
        bedrooms: input.house.bedrooms,
        bathrooms: input.house.bathrooms,
        year_built: input.house.yearBuilt,
        lot_size: input.house.lotSize,
        distance_to_city_center: input.house.distanceToCityCenter,
        school_rating: input.house.schoolRating,
      },
    }),
  });
}

export function marketExportUrl(format: "csv" | "pdf", query: MarketQuery): string {
  const params = queryToSearchParams(query);
  params.delete("page");
  params.delete("size");
  return `/market/export/${format}?${params.toString()}`;
}

export type MarketPropertyRow = MarketProperty;
