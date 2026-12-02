import React, { useEffect, useState } from "react";
import { RiskBadge } from "../components/RiskBadge";
import { DashboardSkeleton } from "../components/Skeletons";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../services/api";
import { RiskAssessment } from "../types";

export const RiskAssessmentsPage: React.FC = () => {
  const { selectedPrimaryId } = useAuth();
  const [items, setItems] = useState<RiskAssessment[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!selectedPrimaryId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    apiFetch<RiskAssessment[]>(`/api/v1/risk/history?user_id=${selectedPrimaryId}&limit=50`)
      .then(setItems)
      .finally(() => setLoading(false));
  }, [selectedPrimaryId]);

  if (loading) return <DashboardSkeleton />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#1A2433]">Risk Assessment History</h1>
        <p className="text-sm text-[#526072]">
          Chronological multi-indicator risk evaluations against personal 30-day baselines and clinical safety rules.
        </p>
      </div>

      <div className="space-y-3">
        {items.length === 0 ? (
          <div className="rounded-xl border border-[#E2E6DF] bg-white p-8 text-center text-sm text-[#526072]">
            No risk assessments recorded yet.
          </div>
        ) : (
          items.map((r) => (
            <article key={r.id} className="rounded-xl border border-[#E2E6DF] bg-white p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <RiskBadge level={r.risk_level} />
                <span className="text-xs text-[#526072] tabular-nums">
                  {new Date(r.evaluated_at).toLocaleString("en-MY")}
                </span>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-[#1A2433]">{r.explanation_text}</p>
              <div className="mt-3 flex flex-wrap gap-4 text-xs text-[#526072] tabular-nums">
                <span>
                  Triggering metrics:{" "}
                  <strong className="text-[#1A2433]">
                    {r.triggering_metrics.length > 0 ? r.triggering_metrics.join(", ") : "None"}
                  </strong>
                </span>
                <span>Anomaly duration: {r.anomaly_duration_hrs} hrs</span>
                <span>24h alert count: {r.daily_alert_count}</span>
                {r.spo2_critical_flag && (
                  <span className="font-semibold text-[#B91C1C]">SpO2 &lt; 95% Safety Override</span>
                )}
              </div>
            </article>
          ))
        )}
      </div>
    </div>
  );
};
