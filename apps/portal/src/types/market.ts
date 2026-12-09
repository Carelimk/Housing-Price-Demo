export interface Range<T> {
  min: T;
  max: T;
}

export interface MarketFilterOptions {
  price: Range<number>;
  square_footage: Range<number>;
  bedrooms: number[];
  bathrooms: number[];
  year_built: Range<number>;
  lot_size: Range<number>;
  distance_to_city_center: Range<number>;
  school_rating: Range<number>;
}

export interface MarketOverview {
  property_count: number;
  median_price: number | null;
  average_price: number | null;
  average_price_per_sqft: number | null;
  average_school_rating: number | null;
  min_price: number | null;
  max_price: number | null;
}

export interface StatisticBucket {
  label: string;
  property_count: number;
  average_price: number | null;
  median_price: number | null;
  average_price_per_sqft: number | null;
}

export interface StatisticsResponse {
  group_by: string;
  buckets: StatisticBucket[];
}

export interface MarketProperty {
  id: number;
  square_footage: number;
  bedrooms: number;
  bathrooms: number;
  year_built: number;
  lot_size: number;
  distance_to_city_center: number;
  school_rating: number;
  price: number;
  price_per_sqft: number;
}

export interface PagedProperties {
  items: MarketProperty[];
  total: number;
  page: number;
  size: number;
}

export interface MarketModelInfo {
  model_version: string;
  algorithm: string;
  metrics?: {
    mae: number;
    rmse: number;
    r2: number;
  };
}

export interface WhatIfInput {
  baselineId: number;
  house: {
    squareFootage: number;
    bedrooms: number;
    bathrooms: number;
    yearBuilt: number;
    lotSize: number;
    distanceToCityCenter: number;
    schoolRating: number;
  };
}

export interface WhatIfResult {
  baseline_id: number;
  baseline_price: number;
  predicted_price: number;
  delta: number;
  warnings: string[];
  model_version: string;
}

export interface MarketQuery {
  priceMin: string;
  priceMax: string;
  bedrooms: string[];
  bathroomsMin: string;
  yearMin: string;
  yearMax: string;
  lotMin: string;
  distanceMax: string;
  schoolMin: string;
  sort: string;
  direction: string;
  page: number;
  size: number;
}
