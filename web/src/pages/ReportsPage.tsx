import React, { useEffect, useState } from "react";
import { Download, FileText } from "lucide-react";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { useAuth } from "../context/AuthContext";
import { apiFetch, downloadPdfReport } from "../services/api";
import { ReportItem } from "../types";

export const ReportsPage: React.FC = () => {
  const { selectedPrimaryId } = useAuth();
  const [days, setDays] = useState<number>(30);
  const [customStart, setCustomStart] = useState("");
  const [customEnd, setCustomEnd] = useState("");
  const [useCustom, setUseCustom] = useState(false);
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadReports = async () => {
    if (!selectedPrimaryId) return;
    try {
      const list = await apiFetch<ReportItem[]>(`/api/v1/reports?user_id=${selectedPrimaryId}`);
      setReports(list);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadReports();
  }, [selectedPrimaryId]);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPrimaryId) return;
    setGenerating(true);
    setError(null);
    try {
      const body = useCustom
        ? {
            user_id: selectedPrimaryId,
            start_date: new Date(customStart).toISOString(),
            end_date: new Date(customEnd).toISOString(),
          }
        : { user_id: selectedPrimaryId, days };
      const created = await apiFetch<ReportItem>("/api/v1/reports/generate", {
        method: "POST",
        body: JSON.stringify(body),
      });
      setReports((prev) => [created, ...prev]);
      await handleDownload(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate PDF report");
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async (reportId: string) => {
    try {
      const blob = await downloadPdfReport(reportId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `carebeacon_clinic_summary_${reportId.slice(0, 8)}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Download failed");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#1A2433]">Clinic Summary PDF Reports</h1>
        <p className="text-sm text-[#526072]">
          Generate and download authorized PDF summaries for clinic consultations.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-[#DC2626] bg-[#FEE2E2] px-4 py-2.5 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}

      <form onSubmit={handleGenerate} className="rounded-xl border border-[#E2E6DF] bg-white p-6 space-y-4">
        <h2 className="text-base font-bold text-[#1A2433]">Generate New Report</h2>
        <div className="flex flex-wrap gap-2">
          {[7, 14, 30].map((d) => (
            <button
              key={d}
              type="button"
              onClick={() => {
                setUseCustom(false);
                setDays(d);
              }}
              className={`rounded-lg px-3.5 py-2 text-xs font-semibold ${
                !useCustom && days === d
                  ? "bg-[#10233E] text-white"
                  : "border border-[#E2E6DF] bg-[#F6F7F4] text-[#1A2433]"
              }`}
            >
              Last {d} Days
            </button>
          ))}
          <button
            type="button"
            onClick={() => setUseCustom(true)}
            className={`rounded-lg px-3.5 py-2 text-xs font-semibold ${
              useCustom ? "bg-[#10233E] text-white" : "border border-[#E2E6DF] bg-[#F6F7F4] text-[#1A2433]"
            }`}
          >
            Custom Date Range
          </button>
        </div>

        {useCustom && (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="startDate" className="block text-xs font-semibold text-[#526072]">
                Start Date
              </label>
              <input
                id="startDate"
                type="date"
                required
                value={customStart}
                onChange={(e) => setCustomStart(e.target.value)}
                className="mt-1 w-full rounded-lg border border-[#E2E6DF] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="endDate" className="block text-xs font-semibold text-[#526072]">
                End Date
              </label>
              <input
                id="endDate"
                type="date"
                required
                value={customEnd}
                onChange={(e) => setCustomEnd(e.target.value)}
                className="mt-1 w-full rounded-lg border border-[#E2E6DF] px-3 py-2 text-sm"
              />
            </div>
          </div>
        )}

        <button
          type="submit"
          disabled={generating || !selectedPrimaryId}
          className="inline-flex items-center gap-2 rounded-lg bg-[#10233E] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#1A355B] disabled:opacity-60"
        >
          <FileText className="h-4 w-4" />
          <span>{generating ? "Generating PDF..." : "Generate & Download Clinic PDF"}</span>
        </button>
      </form>

      <section className="rounded-xl border border-[#E2E6DF] bg-white p-6">
        <h2 className="mb-3 text-base font-bold text-[#1A2433]">Previously Generated Reports</h2>
        {reports.length === 0 ? (
          <p className="text-sm text-[#526072]">No reports generated yet.</p>
        ) : (
          <ul className="divide-y divide-[#E2E6DF]">
            {reports.map((rep) => (
              <li key={rep.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                <div>
                  <p className="font-semibold text-[#1A2433] tabular-nums">
                    {new Date(rep.date_range_start).toLocaleDateString("en-MY")} –{" "}
                    {new Date(rep.date_range_end).toLocaleDateString("en-MY")}
                  </p>
                  <p className="text-xs text-[#526072] tabular-nums">
                    Created {new Date(rep.created_at).toLocaleString("en-MY")}
                  </p>
                </div>
                <button
                  onClick={() => handleDownload(rep.id)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-[#E2E6DF] bg-[#F6F7F4] px-3 py-1.5 text-xs font-semibold text-[#10233E] hover:bg-[#EEF1EC]"
                >
                  <Download className="h-3.5 w-3.5" />
                  <span>Download PDF</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <DisclaimerBanner variant="both" />
    </div>
  );
};
