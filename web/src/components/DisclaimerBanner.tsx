import React from "react";
import { Info, ShieldCheck } from "lucide-react";

export const DisclaimerBanner: React.FC<{ variant?: "hardware" | "ai" | "both" }> = ({ variant = "both" }) => {
  return (
    <div className="space-y-2 text-xs text-[#526072]">
      {(variant === "hardware" || variant === "both") && (
        <div className="flex items-start gap-2.5 rounded-lg border border-[#E2E6DF] bg-[#EEF1EC] px-3.5 py-2.5">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#10233E]" aria-hidden="true" />
          <p>
            <strong className="font-semibold text-[#1A2433]">Wearable Hardware Notice:</strong> Consumer smartwatches
            are not certified by Malaysia&apos;s Medical Device Authority (MDA under KKM via SIRIM). Readings are
            approximate and may vary by device brand, motion, skin perfusion, SpO2 sensor accuracy, and battery level.
          </p>
        </div>
      )}
      {(variant === "ai" || variant === "both") && (
        <div className="flex items-start gap-2.5 rounded-lg border border-[#E2E6DF] bg-white px-3.5 py-2.5">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[#1B7A6E]" aria-hidden="true" />
          <p>
            <strong className="font-semibold text-[#1A2433]">Non-Diagnostic Notice:</strong> CareBeacon provides health
            awareness and wellness support only. Information shown is not a medical diagnosis and must not replace
            advice from licensed healthcare professionals.
          </p>
        </div>
      )}
    </div>
  );
};
