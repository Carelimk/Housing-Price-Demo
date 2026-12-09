export interface HouseFeatures {
  square_footage: number;
  bedrooms: number;
  bathrooms: number;
  year_built: number;
  lot_size: number;
  distance_to_city_center: number;
  school_rating: number;
}

export interface FeatureRange {
  min: number;
  max: number;
}

export interface ModelInfo {
  service_name: string;
  model_name: string;
  model_version: string;
  algorithm: string;
  target: string;
  features: string[];
  intercept: number;
  coefficients: Record<string, number>;
  metrics: { mae: number; rmse: number; r2: number };
  evaluation: Record<string, unknown>;
  feature_ranges?: Record<string, FeatureRange>;
}

export interface Estimate {
  id: string;
  label: string | null;
  house: HouseFeatures;
  predicted_price: number;
  warnings: string[];
  model_version: string;
  created_at: string;
}

export interface HistoryResponse {
  items: Estimate[];
  total: number;
  limit: number;
  offset: number;
}

export interface CompareResponse {
  estimates: Estimate[];
}

export type FieldErrors = Partial<Record<keyof HouseFeatures, string>>;
