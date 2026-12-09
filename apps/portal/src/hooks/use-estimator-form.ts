"use client";

import { useState, useTransition } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";

import { createEstimateAction } from "@/actions/estimates";
import {
  EMPTY_HOUSE,
  EXAMPLE_HOUSE,
  houseSchema,
  type HouseValues,
} from "@/lib/validation";
import type { Estimate } from "@/types";

export function useEstimatorForm() {
  const form = useForm<HouseValues>({
    resolver: zodResolver(houseSchema),
    defaultValues: EMPTY_HOUSE,
    mode: "onBlur",
  });
  const [label, setLabel] = useState("");
  const [result, setResult] = useState<Estimate | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  const onSubmit = form.handleSubmit((values) => {
    startTransition(async () => {
      setError(null);
      form.clearErrors();
      const response = await createEstimateAction({
        label: label.trim() || null,
        house: values,
      });
      if (response.ok) {
        setResult(response.estimate);
        return;
      }
      setError(response.message);
      if (response.fieldErrors) {
        for (const [field, message] of Object.entries(response.fieldErrors)) {
          if (message) {
            form.setError(field as keyof HouseValues, {
              type: "server",
              message,
            });
          }
        }
      }
    });
  });

  function fillExample() {
    form.reset(EXAMPLE_HOUSE);
    setLabel("Example: 1550 sq ft house");
    setResult(null);
    setError(null);
  }

  function resetForm() {
    form.reset(EMPTY_HOUSE);
    setLabel("");
    setResult(null);
    setError(null);
  }

  return {
    form,
    label,
    setLabel,
    result,
    error,
    isPending,
    onSubmit,
    fillExample,
    resetForm,
  };
}
