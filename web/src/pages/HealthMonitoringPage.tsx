import React, { useEffect, useState } from "react";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { DashboardSkeleton } from "../components/Skeletons";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../services/api";
import { TelemetryRecord } from "../types";

export const HealthMonitoringPage: React.FC = () => {
  const { selectedPrimaryId } = useAuth();
  const [horizon, setHorizon] = useState<"daily" | "weekly" | "monthly">("weekly");
  const [records, setRecords] = useState<TelemetryRecord[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!selectedPrimaryId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    apiFetch<TelemetryRecord[]>(`/api/v1/telemetry/history?user_id=${selectedPrimaryId}&horizon=${horizon}&limit=200`)
      .then((res) => setRecords([...res].reverse()))
      .finally(() => setLoading(false));
  }, [selectedPrimaryId, horizon]);

  if (loading) return <DashboardSkeleton />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#1A2433]">Detailed Health Monitoring</h1>
          <p className="text-sm text-[#526072]">
            View-only log of synchronized wearable telemetry and manual home-cuff blood pressure entries.
          </p>
        </div>
        <div className="inline-flex rounded-lg border border-[#E2E6DF] bg-white p-0.5 text-xs font-semibold">
          {(["daily", "weekly", "monthly"] as const).map((h) => (
            <button
              key={h}
              onClick={() => setHorizon(h)}
              className={`rounded-md px-3 py-1.5 capitalize ${
                horizon === h ? "bg-[#10233E] text-white" : "text-[#526072]"
              }`}
            >
              {h}
            </button>
          ))}
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border border-[#E2E6DF] bg-white">
        <table className="min-w-full divide-y divide-[#E2E6DF] text-left text-sm">
          <thead className="bg-[#EEF1EC] text-xs font-semibold uppercase tracking-wide text-[#526072]">
            <tr>
              <th className="px-4 py-3">Timestamp</th>
              <th className="px-4 py-3">HR (bpm)</th>
              <th className="px-4 py-3">SpO2 (%)</th>
              <th className="px-4 py-3">BP (mmHg)</th>
              <th className="px-4 py-3">Steps</th>
              <th className="px-4 py-3">Stress</th>
              <th className="px-4 py-3">Sleep (h)</th>
              <th className="px-4 py-3">Source</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E2E6DF] tabular-nums">
            {records.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-4 py-8 text-center text-[#526072]">
                  No measurements found for this timeframe.
                </td>
              </tr>
            ) : (
              records.map((r) => {
                const spo2Low = r.spo2_percent != null && r.spo2_percent < 95;
                const hrAbn = r.heart_rate_bpm != null && (r.heart_rate_bpm < 60 || r.heart_rate_bpm > 90);
                return (
                  <tr key={r.id} className="hover:bg-[#F6F7F4]">
                    <td className="whitespace-nowrap px-4 py-3 text-xs text-[#526072]">
                      {new Date(r.recorded_at).toLocaleString("en-MY", { dateStyle: "short", timeStyle: "short" })}
                    </td>
                    <td className={`px-4 py-3 font-medium ${hrAbn ? "text-[#9A4D08]" : "text-[#1A2433]"}`}>
                      {r.heart_rate_bpm != null ? r.heart_rate_bpm.toFixed(0) : "—"}
                    </td>
                    <td className={`px-4 py-3 font-medium ${spo2Low ? "font-bold text-[#B91C1C]" : "text-[#1A2433]"}`}>
                      {r.spo2_percent != null ? r.spo2_percent.toFixed(1) : "—"}
                    </td>
                    <td className="px-4 py-3 text-[#1A2433]">
                      {r.systolic_bp != null && r.diastolic_bp != null ? `${r.systolic_bp}/${r.diastolic_bp}` : "—"}
                    </td>
                    <td className="px-4 py-3 text-[#1A2433]">
                      {r.step_count != null ? r.step_count.toLocaleString() : "—"}
                    </td>
                    <td className="px-4 py-3 text-[#1A2433]">
                      {r.stress_score != null ? r.stress_score.toFixed(0) : "—"}
                    </td>
                    <td className="px-4 py-3 text-[#1A2433]">
                      {r.sleep_duration_hrs != null ? r.sleep_duration_hrs.toFixed(1) : "—"}
                    </td>
                    <td className="px-4 py-3 text-xs text-[#526072]">
                      {r.watch_brand || r.device_source}
                      {r.is_demo_data && (
                        <span className="ml-1.5 rounded bg-[#EEF1EC] px-1.5 py-0.5 text-[10px]">Demo</span>
                      )}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      <DisclaimerBanner variant="hardware" />
    </div>
  );
};
