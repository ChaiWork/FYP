import React from "react";

interface BaselineRangeTrackProps {
  value: number | null;
  minScale: number;
  maxScale: number;
  baselineMean?: number | null;
  baselineStd?: number | null;
  statusColor?: "low" | "mod" | "high" | "neutral";
  unit?: string;
}

/**
 * Signature CareBeacon component:
 * Displays the user's rolling 30-day personal baseline corridor (mean ± 1 SD)
 * and marks the latest measurement position along the scale.
 */
export const BaselineRangeTrack: React.FC<BaselineRangeTrackProps> = ({
  value,
  minScale,
  maxScale,
  baselineMean,
  baselineStd,
  statusColor = "low",
  unit = "",
}) => {
  const clampPct = (v: number) => Math.max(2, Math.min(98, ((v - minScale) / (maxScale - minScale)) * 100));

  const dotColors: Record<string, string> = {
    low: "bg-[#1B7A6E] ring-[#E8F5F1]",
    mod: "bg-[#9A4D08] ring-[#FEF3C7]",
    high: "bg-[#B91C1C] ring-[#FEE2E2]",
    neutral: "bg-[#10233E] ring-[#EEF1EC]",
  };

  let bandLeft = 0;
  let bandWidth = 0;
  if (baselineMean != null) {
    const sd = baselineStd && baselineStd > 0 ? baselineStd : (maxScale - minScale) * 0.08;
    const low = clampPct(baselineMean - sd);
    const high = clampPct(baselineMean + sd);
    bandLeft = low;
    bandWidth = Math.max(6, high - low);
  }

  return (
    <div className="mt-3">
      <div className="relative h-2 w-full rounded-full bg-[#EEF1EC]" aria-hidden="true">
        {baselineMean != null && (
          <>
            <div
              className="absolute top-0 h-2 rounded-full bg-[#CBE4DD]"
              style={{ left: `${bandLeft}%`, width: `${bandWidth}%` }}
            />
            <div
              className="absolute -top-0.5 h-3 w-0.5 bg-[#526072]"
              style={{ left: `${clampPct(baselineMean)}%` }}
            />
          </>
        )}
        {value != null && (
          <div
            className={`absolute -top-1 h-4 w-4 -translate-x-1/2 rounded-full ring-2 ${dotColors[statusColor]}`}
            style={{ left: `${clampPct(value)}%` }}
          />
        )}
      </div>
      <div className="mt-1.5 flex items-center justify-between text-[11px] text-[#526072] tabular-nums">
        <span>
          {baselineMean != null ? `30d baseline: ${baselineMean.toFixed(1)}${unit}` : "Building 30d baseline"}
        </span>
        <span>
          {minScale}–{maxScale}
          {unit}
        </span>
      </div>
    </div>
  );
};
