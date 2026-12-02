import React from "react";
import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";
import { BaselineRangeTrack } from "./BaselineRangeTrack";

interface MetricCardProps {
  title: string;
  valueText: string;
  unit: string;
  numericValue: number | null;
  previousValue?: number | null;
  recordedAt: string | null;
  baselineMean?: number | null;
  baselineStd?: number | null;
  minScale: number;
  maxScale: number;
  statusColor?: "low" | "mod" | "high" | "neutral";
  subtitle?: string;
  isDemoData?: boolean;
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  valueText,
  unit,
  numericValue,
  previousValue,
  recordedAt,
  baselineMean,
  baselineStd,
  minScale,
  maxScale,
  statusColor = "low",
  subtitle,
  isDemoData = false,
}) => {
  const delta =
    numericValue != null && previousValue != null ? Number((numericValue - previousValue).toFixed(1)) : null;

  const formattedTime = recordedAt
    ? new Date(recordedAt).toLocaleString("en-MY", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      })
    : "No reading yet";

  return (
    <div className="rounded-xl border border-[#E2E6DF] bg-white p-5 transition-colors duration-150 hover:border-[#C5CDD8]">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-[#526072]">{title}</h3>
          {subtitle && <p className="text-xs text-[#526072]">{subtitle}</p>}
        </div>
        {isDemoData && (
          <span className="rounded bg-[#EEF1EC] px-2 py-0.5 text-[11px] font-medium text-[#526072]">
            Demo Data
          </span>
        )}
      </div>

      <div className="mt-3 flex items-baseline justify-between gap-2">
        <div className="flex items-baseline gap-1.5">
          <span className="text-3xl font-bold tracking-tight text-[#1A2433] tabular-nums">{valueText}</span>
          <span className="text-sm font-medium text-[#526072]">{unit}</span>
        </div>

        {delta !== null && (
          <span className="inline-flex items-center gap-0.5 text-xs font-medium text-[#526072] tabular-nums">
            {delta > 0 ? (
              <ArrowUpRight className="h-3.5 w-3.5" />
            ) : delta < 0 ? (
              <ArrowDownRight className="h-3.5 w-3.5" />
            ) : (
              <Minus className="h-3.5 w-3.5" />
            )}
            {delta > 0 ? `+${delta}` : delta}
          </span>
        )}
      </div>

      <BaselineRangeTrack
        value={numericValue}
        minScale={minScale}
        maxScale={maxScale}
        baselineMean={baselineMean}
        baselineStd={baselineStd}
        statusColor={statusColor}
        unit={unit ? ` ${unit}` : ""}
      />

      <p className="mt-3 text-xs text-[#526072] tabular-nums">Collected: {formattedTime}</p>
    </div>
  );
};
