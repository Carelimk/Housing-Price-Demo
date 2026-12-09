import { FEATURE_KEYS, FEATURE_LABELS, featureValueLabel } from "@/lib/features";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { HouseFeatures } from "@/types";

export function PredictionTable({ house }: { house: HouseFeatures }) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Feature</TableHead>
          <TableHead className="text-right">Value</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {FEATURE_KEYS.map((key) => (
          <TableRow key={key}>
            <TableCell className="text-muted-foreground">{FEATURE_LABELS[key]}</TableCell>
            <TableCell className="text-right font-medium">
              {featureValueLabel(key, house[key])}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
