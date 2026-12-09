import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { FEATURE_KEYS, FEATURE_LABELS, featureValueLabel } from "@/lib/features";
import { formatCurrency, formatDateTime, formatPreciseCurrency } from "@/lib/format";
import type { Estimate } from "@/types";

export function CompareTable({ estimates }: { estimates: Estimate[] }) {
  const [first, second] = estimates;
  const delta = second.predicted_price - first.predicted_price;

  return (
    <div className="rounded-xl border bg-card">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-[180px]">Attribute</TableHead>
            <TableHead>{first.label || "Estimate A"}</TableHead>
            <TableHead>{second.label || "Estimate B"}</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          <TableRow>
            <TableCell className="font-medium">Predicted value</TableCell>
            <TableCell className="text-lg font-semibold text-primary">
              {formatCurrency(first.predicted_price)}
            </TableCell>
            <TableCell className="text-lg font-semibold text-primary">
              {formatCurrency(second.predicted_price)}
            </TableCell>
          </TableRow>
          <TableRow>
            <TableCell className="font-medium">Difference</TableCell>
            <TableCell className="text-muted-foreground">baseline</TableCell>
            <TableCell
              className={delta >= 0 ? "font-medium text-emerald-700" : "font-medium text-red-700"}
            >
              {delta >= 0 ? "+" : ""}
              {formatPreciseCurrency(delta)}
            </TableCell>
          </TableRow>
          {FEATURE_KEYS.map((key) => (
            <TableRow key={key}>
              <TableCell className="font-medium">{FEATURE_LABELS[key]}</TableCell>
              <TableCell>{featureValueLabel(key, first.house[key])}</TableCell>
              <TableCell>{featureValueLabel(key, second.house[key])}</TableCell>
            </TableRow>
          ))}
          <TableRow>
            <TableCell className="font-medium">Created</TableCell>
            <TableCell className="text-muted-foreground">
              {formatDateTime(first.created_at)}
            </TableCell>
            <TableCell className="text-muted-foreground">
              {formatDateTime(second.created_at)}
            </TableCell>
          </TableRow>
          <TableRow>
            <TableCell className="font-medium">Model</TableCell>
            <TableCell>
              <Badge variant="secondary">{first.model_version}</Badge>
            </TableCell>
            <TableCell>
              <Badge variant="secondary">{second.model_version}</Badge>
            </TableCell>
          </TableRow>
          <TableRow>
            <TableCell className="font-medium">Warnings</TableCell>
            <TableCell className="align-top text-xs text-amber-700">
              {first.warnings.length ? first.warnings.join("; ") : "None"}
            </TableCell>
            <TableCell className="align-top text-xs text-amber-700">
              {second.warnings.length ? second.warnings.join("; ") : "None"}
            </TableCell>
          </TableRow>
        </TableBody>
      </Table>
    </div>
  );
}
