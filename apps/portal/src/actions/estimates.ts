"use server";

import { revalidatePath } from "next/cache";

import { ApiError, createEstimate } from "@/lib/api/estimator";
import { houseSchema, type HouseValues } from "@/lib/validation";
import type { Estimate, FieldErrors } from "@/types";

export type CreateEstimateResult =
  | { ok: true; estimate: Estimate }
  | { ok: false; message: string; fieldErrors?: FieldErrors };

const HOUSING_FIELDS = new Set<keyof HouseValues>([
  "square_footage",
  "bedrooms",
  "bathrooms",
  "year_built",
  "lot_size",
  "distance_to_city_center",
  "school_rating",
]);

export async function createEstimateAction(input: {
  label: string | null;
  house: HouseValues;
}): Promise<CreateEstimateResult> {
  const parsed = houseSchema.safeParse(input.house);
  if (!parsed.success) {
    const fieldErrors: FieldErrors = {};
    for (const issue of parsed.error.issues) {
      const key = issue.path[0];
      if (typeof key === "string" && HOUSING_FIELDS.has(key as keyof HouseValues)) {
        fieldErrors[key as keyof HouseValues] = issue.message;
      }
    }
    return {
      ok: false,
      message: "Please correct the highlighted fields.",
      fieldErrors,
    };
  }

  try {
    const estimate = await createEstimate({
      label: input.label?.trim() || null,
      house: parsed.data,
    });
    revalidatePath("/estimator/history");
    return { ok: true, estimate };
  } catch (error) {
    if (error instanceof ApiError) {
      return { ok: false, message: error.message };
    }
    return { ok: false, message: "The estimate could not be created." };
  }
}
