import type { MarketQuery } from "@/types/market";

export type SearchParams = Record<string, string | string[] | undefined>;

function single(value: string | string[] | undefined): string {
  if (Array.isArray(value)) return value[0] ?? "";
  return value ?? "";
}

function positiveInt(value: string, fallback: number): number {
  const parsed = Number.parseInt(value, 10);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback;
}

export function parseMarketQuery(params: SearchParams): MarketQuery {
  const bedroomsRaw = params.bedrooms;
  const bedrooms = (Array.isArray(bedroomsRaw) ? bedroomsRaw : bedroomsRaw ? [bedroomsRaw] : [])
    .filter(Boolean)
    .slice(0, 10);
  const sortParam = single(params.sort);
  const sort = ["price", "price_per_sqft", "square_footage", "year_built", "school_rating", "distance_to_city_center"].includes(sortParam)
    ? sortParam
    : "price";
  const direction = single(params.direction).toLowerCase() === "asc" ? "asc" : "desc";

  return {
    priceMin: single(params.price_min),
    priceMax: single(params.price_max),
    bedrooms,
    bathroomsMin: single(params.bathrooms_min),
    yearMin: single(params.year_min),
    yearMax: single(params.year_max),
    lotMin: single(params.lot_min),
    distanceMax: single(params.distance_max),
    schoolMin: single(params.school_min),
    sort,
    direction,
    page: positiveInt(single(params.page), 1),
    size: 10,
  };
}

export function queryToSearchParams(query: MarketQuery): URLSearchParams {
  const params = new URLSearchParams();
  const entries: Array<[string, string]> = [
    ["price_min", query.priceMin],
    ["price_max", query.priceMax],
    ["bathrooms_min", query.bathroomsMin],
    ["year_min", query.yearMin],
    ["year_max", query.yearMax],
    ["lot_min", query.lotMin],
    ["distance_max", query.distanceMax],
    ["school_min", query.schoolMin],
  ];
  for (const [key, value] of entries) {
    if (value) params.set(key, value);
  }
  for (const bedroom of query.bedrooms) {
    if (bedroom) params.append("bedrooms", bedroom);
  }
  params.set("sort", query.sort || "price");
  params.set("direction", query.direction || "desc");
  params.set("page", String(query.page || 1));
  params.set("size", String(query.size || 10));
  return params;
}

export function filterKey(query: MarketQuery): string {
  return JSON.stringify({
    priceMin: query.priceMin,
    priceMax: query.priceMax,
    bedrooms: query.bedrooms,
    bathroomsMin: query.bathroomsMin,
    yearMin: query.yearMin,
    yearMax: query.yearMax,
    lotMin: query.lotMin,
    distanceMax: query.distanceMax,
    schoolMin: query.schoolMin,
  });
}

export function hasActiveFilters(query: MarketQuery): boolean {
  return Boolean(
    query.priceMin ||
      query.priceMax ||
      query.bedrooms.length ||
      query.bathroomsMin ||
      query.yearMin ||
      query.yearMax ||
      query.lotMin ||
      query.distanceMax ||
      query.schoolMin,
  );
}

export function formatFilterSummary(query: MarketQuery): string {
  const parts: string[] = [];
  if (query.priceMin || query.priceMax) {
    parts.push(`price ${query.priceMin || "min"}–${query.priceMax || "max"}`);
  }
  if (query.bedrooms.length) parts.push(`${query.bedrooms.join("/")} bedrooms`);
  if (query.bathroomsMin) parts.push(`bath ≥ ${query.bathroomsMin}`);
  if (query.schoolMin) parts.push(`school ≥ ${query.schoolMin}`);
  if (query.distanceMax) parts.push(`distance ≤ ${query.distanceMax}`);
  return parts.length ? parts.join(" · ") : "All properties";
}
