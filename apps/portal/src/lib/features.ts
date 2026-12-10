import type { HouseFeatures } from "@/types";

export const FEATURE_LABELS: Record<keyof HouseFeatures, string> = {
  square_footage: "Square footage",
  bedrooms: "Bedrooms",
  bathrooms: "Bathrooms",
  year_built: "Year built",
  lot_size: "Lot size",
  distance_to_city_center: "Distance to city centre",
  school_rating: "School rating",
};

export const FEATURE_HINTS: Record<keyof HouseFeatures, string> = {
  square_footage: "Living area in square feet",
  bedrooms: "Fractional values are accepted; import warns on non-integers",
  bathrooms: "Fractional values such as 2.5 are allowed",
  year_built: "Between 1800 and 2100",
  lot_size: "Land area",
  distance_to_city_center: "Use the dataset's distance unit",
  school_rating: "Observed 0–10 scale",
};

export const FEATURE_KEYS = Object.keys(FEATURE_LABELS) as (keyof HouseFeatures)[];

export function featureValueLabel(key: keyof HouseFeatures, value: number): string {
  if (key === "school_rating") return value.toFixed(1);
  if (key === "bedrooms" || key === "bathrooms")
    return Number.isInteger(value) ? value.toFixed(0) : value.toFixed(1);
  return new Intl.NumberFormat("en-US").format(value);
}
