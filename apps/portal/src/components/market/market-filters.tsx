"use client";

import { useRouter } from "next/navigation";
import { RotateCcw, SlidersHorizontal } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { MarketFilterOptions, MarketQuery } from "@/types/market";

export function MarketFilters({
  options,
  initial,
}: {
  options: MarketFilterOptions;
  initial: MarketQuery;
}) {
  const router = useRouter();

  function apply(formData: FormData) {
    const params = new URLSearchParams();
    const fields = [
      "price_min",
      "price_max",
      "bathrooms_min",
      "year_min",
      "year_max",
      "lot_min",
      "distance_max",
      "school_min",
    ] as const;
    for (const field of fields) {
      const value = String(formData.get(field) ?? "").trim();
      if (value) params.set(field, value);
    }
    for (const bedroom of formData.getAll("bedrooms")) {
      const value = String(bedroom).trim();
      if (value) params.append("bedrooms", value);
    }
    params.set("sort", initial.sort);
    params.set("direction", initial.direction);
    router.push(`/market?${params.toString()}`);
  }

  return (
    <Card>
      <CardHeader className="pb-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <SlidersHorizontal className="h-4 w-4 text-primary" aria-hidden="true" />
            Market filters
          </CardTitle>
          <Badge variant="outline">50-property demo dataset</Badge>
        </div>
      </CardHeader>
      <CardContent>
        <form
          key={JSON.stringify(initial)}
          onSubmit={(event) => {
            event.preventDefault();
            apply(new FormData(event.currentTarget));
          }}
          className="space-y-4"
        >
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="space-y-1.5">
              <Label htmlFor="price_min">Price min</Label>
              <Input
                id="price_min"
                name="price_min"
                type="number"
                min={0}
                placeholder={String(options.price.min)}
                defaultValue={initial.priceMin}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="price_max">Price max</Label>
              <Input
                id="price_max"
                name="price_max"
                type="number"
                min={0}
                placeholder={String(options.price.max)}
                defaultValue={initial.priceMax}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="bathrooms_min">Bathrooms min</Label>
              <Input
                id="bathrooms_min"
                name="bathrooms_min"
                type="number"
                step="0.5"
                min={0}
                placeholder={String(options.bathrooms[0] ?? 1)}
                defaultValue={initial.bathroomsMin}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="school_min">School rating min</Label>
              <Input
                id="school_min"
                name="school_min"
                type="number"
                step="0.1"
                min={0}
                max={10}
                placeholder={String(options.school_rating.min)}
                defaultValue={initial.schoolMin}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="year_min">Year built min</Label>
              <Input
                id="year_min"
                name="year_min"
                type="number"
                min={1800}
                max={2100}
                placeholder={String(options.year_built.min)}
                defaultValue={initial.yearMin}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="year_max">Year built max</Label>
              <Input
                id="year_max"
                name="year_max"
                type="number"
                min={1800}
                max={2100}
                placeholder={String(options.year_built.max)}
                defaultValue={initial.yearMax}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="lot_min">Lot size min</Label>
              <Input
                id="lot_min"
                name="lot_min"
                type="number"
                min={0}
                placeholder={String(options.lot_size.min)}
                defaultValue={initial.lotMin}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="distance_max">Distance max</Label>
              <Input
                id="distance_max"
                name="distance_max"
                type="number"
                step="0.1"
                min={0}
                placeholder={String(options.distance_to_city_center.max)}
                defaultValue={initial.distanceMax}
              />
            </div>
          </div>

          <fieldset>
            <legend className="mb-2 text-sm font-medium">Bedrooms</legend>
            <div className="flex flex-wrap gap-4">
              {options.bedrooms.map((bedroom) => (
                <label
                  key={bedroom}
                  className="flex items-center gap-2 text-sm text-muted-foreground"
                >
                  <input
                    type="checkbox"
                    name="bedrooms"
                    value={bedroom}
                    defaultChecked={initial.bedrooms.includes(String(bedroom))}
                    className="h-4 w-4 accent-teal-700"
                  />
                  {bedroom} bedrooms
                </label>
              ))}
            </div>
          </fieldset>

          <div className="flex flex-wrap items-center gap-2">
            <Button type="submit">Apply filters</Button>
            <Button
              type="button"
              variant="ghost"
              onClick={() => router.push("/market")}
            >
              <RotateCcw className="h-4 w-4" />
              Reset
            </Button>
            <span className="text-xs text-muted-foreground">
              {initial.priceMin || initial.priceMax
                ? `Price ${initial.priceMin || "min"} – ${initial.priceMax || "max"}`
                : "No price filter"}
            </span>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
