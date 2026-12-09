import { z } from "zod";

import type { HouseFeatures } from "@/types";

export const houseSchema = z.object({
  square_footage: z
    .number({ error: "Square footage must be a number" })
    .int("Square footage must be a whole number")
    .positive("Square footage must be greater than zero"),
  bedrooms: z
    .number({ error: "Bedrooms must be a number" })
    .int("Bedrooms must be a whole number")
    .min(0, "Bedrooms cannot be negative"),
  bathrooms: z
    .number({ error: "Bathrooms must be a number" })
    .min(0, "Bathrooms cannot be negative"),
  year_built: z
    .number({ error: "Year built must be a number" })
    .int("Year built must be a whole number")
    .min(1800, "Year built must be 1800 or later")
    .max(2100, "Year built must be 2100 or earlier"),
  lot_size: z
    .number({ error: "Lot size must be a number" })
    .positive("Lot size must be greater than zero"),
  distance_to_city_center: z
    .number({ error: "Distance must be a number" })
    .min(0, "Distance cannot be negative"),
  school_rating: z
    .number({ error: "School rating must be a number" })
    .min(0, "School rating cannot be below 0")
    .max(10, "School rating cannot exceed 10"),
});

export type HouseValues = z.infer<typeof houseSchema>;

export const EMPTY_HOUSE: Partial<HouseValues> = {
  square_footage: undefined,
  bedrooms: undefined,
  bathrooms: undefined,
  year_built: undefined,
  lot_size: undefined,
  distance_to_city_center: undefined,
  school_rating: undefined,
};

export const EXAMPLE_HOUSE: HouseFeatures = {
  square_footage: 1550,
  bedrooms: 3,
  bathrooms: 2,
  year_built: 1997,
  lot_size: 6800,
  distance_to_city_center: 4.1,
  school_rating: 7.6,
};
