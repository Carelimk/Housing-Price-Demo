"use server";

import { MarketApiError, runWhatIf } from "@/lib/api/market";
import type { WhatIfInput, WhatIfResult } from "@/types/market";

export type WhatIfActionResult =
  | { ok: true; result: WhatIfResult }
  | { ok: false; message: string };

export async function runWhatIfAction(input: WhatIfInput): Promise<WhatIfActionResult> {
  try {
    return { ok: true, result: await runWhatIf(input) };
  } catch (error) {
    if (error instanceof MarketApiError) {
      return { ok: false, message: error.message };
    }
    return { ok: false, message: "The what-if analysis could not be completed." };
  }
}
