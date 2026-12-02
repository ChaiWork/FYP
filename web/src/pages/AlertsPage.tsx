import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, PhoneCall } from "lucide-react";
import { RiskBadge } from "../components/RiskBadge";
import { DashboardSkeleton } from "../components/Skeletons";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../services/api";
import { AlertItem } from "../types";

export const AlertsPage: React.FC = () => {
  const { selectedPrimaryId } = useAuth();
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAlerts = async () => {
    if (!selectedPrimaryId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const data = await apiFetch<AlertItem[]>(`/api/v1/alerts?user_id=${selectedPrimaryId}&limit=100`);
      setAlerts(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load alerts");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAlerts();
  }, [selectedPrimaryId]);

  const handleRespond = async (alertId: string, responseType: "SEEKING_HELP" | "IGNORE") => {
    setBusyId(alertId);
    setError(null);
    try {
      const updated = await apiFetch<AlertItem>(`/api/v1/alerts/${alertId}/respond`, {
        method: "PATCH",
        body: JSON.stringify({ response_type: responseType }),
      });
      setAlerts((prev) => prev.map((a) => (a.id === alertId ? updated : a)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record response");
    } finally {
      setBusyId(null);
    }
  };

  if (loading) return <DashboardSkeleton />;

  const escalationAlert = alerts.find((a) => a.escalation_required);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#1A2433]">Alerts &amp; Notifications</h1>
        <p className="text-sm text-[#526072]">
          Respond to health alerts using <strong>Seeking Help</strong> or <strong>Ignore</strong>. Repeated ignored
          alerts trigger a clinic intervention warning.
        </p>
      </div>

      {escalationAlert && (
        <div
          role="alert"
          className="flex items-start gap-3 rounded-xl border border-[#DC2626] bg-[#FEE2E2] p-4 text-[#B91C1C]"
        >
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
          <div>
            <p className="font-bold">Repeated Ignored Alerts — Intervention Recommended</p>
            <p className="mt-1 text-sm">
              Multiple consecutive alerts ({escalationAlert.consecutive_ignore_count}) have been marked as Ignore while
              elevated health risk persists. Please check on the individual directly or arrange a clinical evaluation.
            </p>
          </div>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-[#DC2626] bg-[#FEE2E2] px-4 py-2.5 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}

      <div className="space-y-3">
        {alerts.length === 0 ? (
          <div className="rounded-xl border border-[#E2E6DF] bg-white p-8 text-center text-sm text-[#526072]">
            No alerts have been generated yet.
          </div>
        ) : (
          alerts.map((a) => (
            <div key={a.id} className="rounded-xl border border-[#E2E6DF] bg-white p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <RiskBadge level={a.risk_severity} />
                  <span className="rounded bg-[#EEF1EC] px-2 py-0.5 text-xs font-semibold text-[#1A2433]">
                    {a.alert_type.replace("_", " ")}
                  </span>
                  {a.status === "SUPPRESSED" && (
                    <span className="text-xs text-[#526072]">(Cooldown suppressed push)</span>
                  )}
                </div>
                <span className="text-xs text-[#526072] tabular-nums">
                  {new Date(a.created_at).toLocaleString("en-MY")}
                </span>
              </div>

              <p className="mt-3 text-sm text-[#1A2433]">{a.message}</p>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-[#E2E6DF] pt-3">
                <div className="text-xs text-[#526072]">
                  Current Response:{" "}
                  <strong className="text-[#1A2433]">{a.response_type.replace("_", " ")}</strong>
                  {a.responded_at && (
                    <span className="ml-2 tabular-nums">
                      ({new Date(a.responded_at).toLocaleString("en-MY")})
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  <button
                    disabled={busyId === a.id}
                    onClick={() => handleRespond(a.id, "SEEKING_HELP")}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                      a.response_type === "SEEKING_HELP"
                        ? "bg-[#1B7A6E] text-white"
                        : "border border-[#99D5C9] bg-[#E8F5F1] text-[#1B7A6E] hover:bg-[#d3ede5]"
                    }`}
                  >
                    {a.response_type === "SEEKING_HELP" ? (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    ) : (
                      <PhoneCall className="h-3.5 w-3.5" />
                    )}
                    <span>Seeking Help</span>
                  </button>

                  <button
                    disabled={busyId === a.id}
                    onClick={() => handleRespond(a.id, "IGNORE")}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                      a.response_type === "IGNORE"
                        ? "bg-[#526072] text-white"
                        : "border border-[#E2E6DF] bg-[#F6F7F4] text-[#526072] hover:bg-[#EEF1EC]"
                    }`}
                  >
                    <span>Ignore</span>
                  </button>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
