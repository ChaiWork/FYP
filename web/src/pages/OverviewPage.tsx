import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, Bell, Clock, Link2, RefreshCw } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { MetricCard } from "../components/MetricCard";
import { RiskBadge } from "../components/RiskBadge";
import { DashboardSkeleton } from "../components/Skeletons";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../services/api";
import {
  AlertItem,
  BaselineItem,
  LatestMetricsResponse,
  RiskAssessment,
  SyncStatus,
  TelemetryRecord,
} from "../types";

export const OverviewPage: React.FC = () => {
  const { user, links, selectedPrimaryId } = useAuth();
  const [horizon, setHorizon] = useState<"daily" | "weekly" | "monthly">("weekly");
  const [latest, setLatest] = useState<LatestMetricsResponse | null>(null);
  const [baselines, setBaselines] = useState<Record<string, BaselineItem>>({});
  const [risk, setRisk] = useState<RiskAssessment | null>(null);
  const [sync, setSync] = useState<SyncStatus | null>(null);
  const [history, setHistory] = useState<TelemetryRecord[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const activeLink = links.find((l) => l.primary_user_id === selectedPrimaryId);

  const loadData = async () => {
    if (!selectedPrimaryId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [latestRes, baseRes, riskRes, syncRes, histRes, alertRes] = await Promise.all([
        apiFetch<LatestMetricsResponse>(`/api/v1/telemetry/latest?user_id=${selectedPrimaryId}`),
        apiFetch<BaselineItem[]>(`/api/v1/baseline?user_id=${selectedPrimaryId}`),
        apiFetch<RiskAssessment>(`/api/v1/risk/current?user_id=${selectedPrimaryId}`),
        apiFetch<SyncStatus>(`/api/v1/telemetry/sync-status?user_id=${selectedPrimaryId}`),
        apiFetch<TelemetryRecord[]>(`/api/v1/telemetry/history?user_id=${selectedPrimaryId}&horizon=${horizon}`),
        apiFetch<AlertItem[]>(`/api/v1/alerts?user_id=${selectedPrimaryId}&limit=5`),
      ]);
      setLatest(latestRes);
      const bMap: Record<string, BaselineItem> = {};
      baseRes.forEach((b) => (bMap[b.metric] = b));
      setBaselines(bMap);
      setRisk(riskRes);
      setSync(syncRes);
      setHistory(histRes);
      setAlerts(alertRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [selectedPrimaryId, horizon]);

  if (!selectedPrimaryId) {
    return (
      <div className="rounded-xl border border-[#E2E6DF] bg-white p-8 text-center">
        <Link2 className="mx-auto h-10 w-10 text-[#10233E]" />
        <h1 className="mt-4 text-xl font-bold text-[#1A2433]">No Primary User Linked Yet</h1>
        <p className="mx-auto mt-2 max-w-md text-sm text-[#526072]">
          Ask the individual you are caring for to generate a CareBeacon pairing code in their mobile app, then enter
          it in Profile &amp; Settings.
        </p>
        <Link
          to="/settings"
          className="mt-5 inline-flex items-center rounded-lg bg-[#10233E] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#1A355B]"
        >
          Link with Pairing Code
        </Link>
      </div>
    );
  }

  if (loading) return <DashboardSkeleton />;

  if (error) {
    return (
      <div className="rounded-xl border border-[#DC2626] bg-[#FEE2E2] p-6 text-[#B91C1C]">
        <p className="font-semibold">Unable to load CareBeacon overview</p>
        <p className="mt-1 text-sm">{error}</p>
        <button onClick={loadData} className="mt-3 rounded-lg bg-[#10233E] px-3 py-1.5 text-xs font-semibold text-white">
          Retry
        </button>
      </div>
    );
  }

  const hrBase = baselines["heart_rate"];
  const spo2Base = baselines["spo2"];
  const stepsBase = baselines["steps"];
  const stressBase = baselines["stress"];
  const sleepBase = baselines["sleep"];

  const chartData = history.map((h) => ({
    date: new Date(h.recorded_at).toLocaleDateString("en-MY", { month: "short", day: "numeric" }),
    hr: h.heart_rate_bpm,
    spo2: h.spo2_percent,
  }));

  const unrespondedCount = alerts.filter((a) => a.response_type === "PENDING").length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-[#1A2433]">
            Welcome, {user?.full_name.split(" ")[0]}
          </h1>
          <p className="text-sm text-[#526072]">
            Monitoring <strong className="text-[#1A2433]">{activeLink?.primary_user_name || "Primary User"}</strong>
            {sync?.last_sync_at && (
              <span className="ml-2 tabular-nums">
                · Last sync: {new Date(sync.last_sync_at).toLocaleString("en-MY", { dateStyle: "medium", timeStyle: "short" })}
              </span>
            )}
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            to="/alerts"
            className="inline-flex items-center gap-2 rounded-lg border border-[#E2E6DF] bg-white px-3.5 py-2 text-sm font-medium text-[#1A2433] hover:bg-[#EEF1EC]"
          >
            <Bell className="h-4 w-4 text-[#10233E]" />
            <span>Alerts</span>
            {unrespondedCount > 0 && (
              <span className="rounded-full bg-[#B91C1C] px-2 py-0.5 text-xs font-bold text-white tabular-nums">
                {unrespondedCount}
              </span>
            )}
          </Link>
          <button
            onClick={loadData}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#E2E6DF] bg-white px-3 py-2 text-sm font-medium text-[#10233E] hover:bg-[#EEF1EC]"
          >
            <RefreshCw className="h-4 w-4" />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* Stale Data Warning */}
      {sync?.is_stale && (
        <div className="flex items-start gap-3 rounded-xl border border-[#F59E0B] bg-[#FEF3C7] p-4 text-[#9A4D08]">
          <Clock className="mt-0.5 h-5 w-5 shrink-0" />
          <div>
            <p className="font-semibold">Wearable Data Outdated or Missing</p>
            <p className="text-sm">
              {sync.hours_since_last_sync != null
                ? `No new wearable readings have synced for ${sync.hours_since_last_sync} hours.`
                : "No wearable readings have been received yet."}{" "}
              Please check that the smartwatch is charged and Android Health Connect is enabled.
            </p>
          </div>
        </div>
      )}

      {/* Overall Health Status Summary */}
      {risk && (
        <section className="rounded-xl border border-[#E2E6DF] bg-white p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-bold text-[#1A2433]">Overall Health Status</h2>
              <p className="text-xs text-[#526072] tabular-nums">
                Evaluated {new Date(risk.evaluated_at).toLocaleString("en-MY")} · Status: {sync?.connection_status}
              </p>
            </div>
            <RiskBadge level={risk.risk_level} size="lg" />
          </div>
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-[#1A2433]">{risk.explanation_text}</p>
        </section>
      )}

      {/* Six Health Metric Cards */}
      {latest && (
        <section aria-label="Six core health metrics">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
            <MetricCard
              title="Heart Rate"
              valueText={latest.heart_rate.value != null ? latest.heart_rate.value.toFixed(0) : "—"}
              unit="bpm"
              numericValue={latest.heart_rate.value}
              previousValue={latest.heart_rate.previous}
              recordedAt={latest.heart_rate.recorded_at}
              baselineMean={hrBase?.mean}
              baselineStd={hrBase?.std_dev}
              minScale={40}
              maxScale={140}
              statusColor={
                latest.heart_rate.value != null && (latest.heart_rate.value < 60 || latest.heart_rate.value > 90)
                  ? "mod"
                  : "low"
              }
              isDemoData={latest.heart_rate.is_demo_data}
            />

            <MetricCard
              title="Blood Oxygen (SpO2)"
              valueText={latest.spo2.value != null ? latest.spo2.value.toFixed(1) : "—"}
              unit="%"
              numericValue={latest.spo2.value}
              previousValue={latest.spo2.previous}
              recordedAt={latest.spo2.recorded_at}
              baselineMean={spo2Base?.mean}
              baselineStd={spo2Base?.std_dev}
              minScale={88}
              maxScale={100}
              statusColor={latest.spo2.value != null && latest.spo2.value < 95 ? "high" : "low"}
              isDemoData={latest.spo2.is_demo_data}
            />

            <MetricCard
              title="Blood Pressure (Manual Cuff)"
              valueText={
                latest.blood_pressure.systolic != null && latest.blood_pressure.diastolic != null
                  ? `${latest.blood_pressure.systolic}/${latest.blood_pressure.diastolic}`
                  : "—"
              }
              unit="mmHg"
              numericValue={latest.blood_pressure.systolic}
              previousValue={latest.blood_pressure.previous_systolic}
              recordedAt={latest.blood_pressure.recorded_at}
              minScale={80}
              maxScale={180}
              statusColor="neutral"
              subtitle="Logged from home BP cuff"
            />

            <MetricCard
              title="Daily Steps"
              valueText={latest.steps.value != null ? latest.steps.value.toLocaleString() : "—"}
              unit="steps"
              numericValue={latest.steps.value}
              previousValue={latest.steps.previous}
              recordedAt={latest.steps.recorded_at}
              baselineMean={stepsBase?.mean}
              baselineStd={stepsBase?.std_dev}
              minScale={0}
              maxScale={12000}
              statusColor="low"
              isDemoData={latest.steps.is_demo_data}
            />

            <MetricCard
              title="Stress Level"
              valueText={latest.stress.value != null ? latest.stress.value.toFixed(0) : "—"}
              unit="/ 100"
              numericValue={latest.stress.value}
              previousValue={latest.stress.previous}
              recordedAt={latest.stress.recorded_at}
              baselineMean={stressBase?.mean}
              baselineStd={stressBase?.std_dev}
              minScale={0}
              maxScale={100}
              statusColor={latest.stress.value != null && latest.stress.value >= 75 ? "mod" : "low"}
              isDemoData={latest.stress.is_demo_data}
            />

            <MetricCard
              title="Sleep Duration"
              valueText={latest.sleep.value != null ? latest.sleep.value.toFixed(1) : "—"}
              unit="hours"
              numericValue={latest.sleep.value}
              previousValue={latest.sleep.previous}
              recordedAt={latest.sleep.recorded_at}
              baselineMean={sleepBase?.mean}
              baselineStd={sleepBase?.std_dev}
              minScale={3}
              maxScale={11}
              statusColor={
                latest.sleep.value != null && (latest.sleep.value < 6 || latest.sleep.value > 9) ? "mod" : "low"
              }
              isDemoData={latest.sleep.is_demo_data}
            />
          </div>
        </section>
      )}

      {/* Trend Chart + Recent Activity */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="rounded-xl border border-[#E2E6DF] bg-white p-5 lg:col-span-2">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-bold text-[#1A2433]">Heart Rate vs. 30-Day Baseline</h2>
              <p className="text-xs text-[#526072]">Shaded band shows resting reference range (60–90 bpm)</p>
            </div>
            <div className="inline-flex rounded-lg border border-[#E2E6DF] bg-[#F6F7F4] p-0.5 text-xs font-semibold">
              {(["daily", "weekly", "monthly"] as const).map((h) => (
                <button
                  key={h}
                  onClick={() => setHorizon(h)}
                  className={`rounded-md px-3 py-1 capitalize transition-colors ${
                    horizon === h ? "bg-[#10233E] text-white" : "text-[#526072] hover:text-[#1A2433]"
                  }`}
                >
                  {h}
                </button>
              ))}
            </div>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E6DF" />
                <XAxis dataKey="date" tick={{ fontSize: 12, fill: "#526072" }} />
                <YAxis domain={[45, 120]} tick={{ fontSize: 12, fill: "#526072" }} />
                <Tooltip />
                <ReferenceArea y1={60} y2={90} fill="#E8F5F1" fillOpacity={0.7} />
                <Line type="monotone" dataKey="hr" name="Heart Rate (bpm)" stroke="#10233E" strokeWidth={2.5} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-xl border border-[#E2E6DF] bg-white p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-bold text-[#1A2433]">Recent Activity &amp; Alerts</h2>
            <Link to="/alerts" className="text-xs font-semibold text-[#10233E] hover:underline">
              View all
            </Link>
          </div>
          {alerts.length === 0 ? (
            <p className="text-sm text-[#526072]">No recent alerts or warnings.</p>
          ) : (
            <ul className="space-y-3">
              {alerts.map((a) => (
                <li key={a.id} className="rounded-lg border border-[#E2E6DF] bg-[#F6F7F4] p-3 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1 font-bold text-[#1A2433]">
                      <AlertCircle className="h-3.5 w-3.5 text-[#10233E]" />
                      {a.alert_type} · {a.risk_severity}
                    </span>
                    <span className="font-semibold text-[#526072]">{a.response_type.replace("_", " ")}</span>
                  </div>
                  <p className="mt-1 line-clamp-2 text-[#526072]">{a.message}</p>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <DisclaimerBanner variant="both" />
    </div>
  );
};
