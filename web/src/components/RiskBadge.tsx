import React from "react";
import { AlertTriangle, CheckCircle2, ShieldAlert } from "lucide-react";

interface RiskBadgeProps {
  level: string;
  size?: "sm" | "lg";
}

export const RiskBadge: React.FC<RiskBadgeProps> = ({ level, size = "sm" }) => {
  const norm = level.toUpperCase();
  const isHigh = norm.includes("HIGH") || norm.includes("URGENT");
  const isMod = norm.includes("MODERATE");

  const config = isHigh
    ? {
        label: "High — Emergency",
        bg: "bg-[#FEE2E2]",
        text: "text-[#B91C1C]",
        border: "border-[#DC2626]",
        Icon: ShieldAlert,
      }
    : isMod
    ? {
        label: "Moderate — Unfit",
        bg: "bg-[#FEF3C7]",
        text: "text-[#9A4D08]",
        border: "border-[#F59E0B]",
        Icon: AlertTriangle,
      }
    : {
        label: "Low — Fit",
        bg: "bg-[#E8F5F1]",
        text: "text-[#1B7A6E]",
        border: "border-[#99D5C9]",
        Icon: CheckCircle2,
      };

  const { label, bg, text, border, Icon } = config;
  const pad = size === "lg" ? "px-3.5 py-1.5 text-sm" : "px-2.5 py-1 text-xs";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-semibold ${bg} ${text} ${border} ${pad}`}
    >
      <Icon className={size === "lg" ? "h-4 w-4" : "h-3.5 w-3.5"} aria-hidden="true" />
      <span>{label}</span>
    </span>
  );
};
