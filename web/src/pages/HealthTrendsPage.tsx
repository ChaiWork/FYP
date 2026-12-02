import React, { useEffect, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DashboardSkeleton } from "../components/Skeletons";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../services/api";
import { BaselineItem, TelemetryRecord } from "../types";

export const HealthTrendsPage: React.FC = () => {
  const { selectedPrimaryId } = useAuth();
  const [horizon, setHorizon] = useState<"daily" | "weekly" | "monthly">("monthly");
  const [history, setHistory] = useState<TelemetryRecord[]>([]);
  const [baselines, setBaselines] = useState<Record<string, BaselineItem>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!selectedPrimaryId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    Promise.all([
      apiFetch<TelemetryRecord[]>(`/api/v1/telemetry/history?user_id=${selectedPrimaryId}&horizon=${horizon}&limit=200`),
      apiFetch<BaselineItem[]>(`/api/v1/baseline?user_id=${selectedPrimaryId}`),
    ])
      .then(([hist, base]) => {
        setHistory(hist);
        const map: Record<string, BaselineItem> = {};
        base.forEach((b) => (map[b.metric] = b));
        setBaselines(map);
      })
      .finally(() => setLoading(false));
  }, [selectedPrimaryId, horizon]);

  if (loading) return <DashboardSkeleton />;

  const data = history.map((h) => ({
    date: new Date(h.recorded_at).toLocaleDateString("en-MY", { month: "short", day: "numeric" }),
    heart_rate: h.heart_rate_bpm,
    spo2: h.spo2_percent,
    steps: h.step_count,
    stress: h.stress_score,
    sleep: h.sleep_duration_hrs,
    systolic: h.systolic_bp,
  }));

  const charts = [
    { key: "heart_rate", title: "Heart Rate (bpm)", color: "#10233E", base: baselines["heart_rate"]?.mean, domain: [45, 130] },
    { key: "spo2", title: "Blood Oxygen SpO2 (%)", color: "#1B7A6E", base: baselines["spo2"]?.mean, domain: [88, 100] },
    { key: "sleep", title: "Sleep Duration (hours)", color: "#2B5B84", base: baselines["sleep"]?.mean, domain: [3, 11] },
    { key: "stress", title: "Stress Score (0–100)", color: "#9A4D08", base: baselines["stress"]?.mean, domain: [0, 100] },
    { key: "steps", title: "Daily Steps", color: "#1B7A6E", base: baselines["steps"]?.mean, domain: [0, "auto"] },
    { key: "systolic", title: "Systolic Blood Pressure (mmHg, manual)", color: "#B91C1C", base: null, domain: [80, 180] },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#1A2433]">Health Trends &amp; 30-Day Baselines</h1>
          <p className="text-sm text-[#526072]">Dashed line indicates the primary user&apos;s rolling 30-day personal mean.</p>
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

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {charts.map((c) => (
          <div key={c.key} className="rounded-xl border border-[#E2E6DF] bg-white p-5">
            <h2 className="mb-3 text-base font-bold text-[#1A2433]">{c.title}</h2>
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E6DF" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#526072" }} />
                  <YAxis domain={c.domain as [number | string, number | string]} tick={{ fontSize: 11, fill: "#526072" }} />
                  <Tooltip />
                  {c.base != null && (
                    <ReferenceLine
                      y={c.base}
                      stroke="#526072"
                      strokeDasharray="4 4"
                      label={{ value: `30d avg: ${c.base.toFixed(1)}`, fontSize: 10, fill: "#526072" }}
                    />
                  )}
                  <Line type="monotone" dataKey={c.key} stroke={c.color} strokeWidth={2} dot={{ r: 2.5 }} connectNulls />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
