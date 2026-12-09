"use client";

import { useMemo, useState } from "react";

export function useComparisonSelection() {
  const [selected, setSelected] = useState<string[]>([]);

  function toggle(id: string) {
    setSelected((current) => {
      if (current.includes(id)) {
        return current.filter((item) => item !== id);
      }
      if (current.length >= 2) {
        return current;
      }
      return [...current, id];
    });
  }

  function clear() {
    setSelected([]);
  }

  const canCompare = selected.length === 2;
  const compareHref = useMemo(() => {
    if (!canCompare) {
      return "/estimator/history";
    }
    return `/estimator/compare?ids=${encodeURIComponent(selected.join(","))}`;
  }, [canCompare, selected]);

  return {
    selected,
    toggle,
    clear,
    canCompare,
    isSelected: (id: string) => selected.includes(id),
    isDisabled: (id: string) =>
      selected.length >= 2 && !selected.includes(id),
    compareHref,
  };
}
