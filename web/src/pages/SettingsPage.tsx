import React, { useState } from "react";
import { Lock } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../services/api";

export const SettingsPage: React.FC = () => {
  const { user, links, refreshLinks, setSelectedPrimaryId } = useAuth();
  const [pairingCode, setPairingCode] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleRedeem = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setStatusMsg(null);
    try {
      const res = await apiFetch<{ primary_user_id: string; primary_user_name?: string }>("/api/v1/caregiver/link", {
        method: "POST",
        body: JSON.stringify({ pairing_code: pairingCode.trim().toUpperCase() }),
      });
      await refreshLinks();
      setSelectedPrimaryId(res.primary_user_id);
      setPairingCode("");
      setStatusMsg(`Successfully linked (view-only) to ${res.primary_user_name || "primary user"}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to redeem pairing code");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#1A2433]">Profile &amp; Caregiver Linking</h1>
        <p className="text-sm text-[#526072]">Manage your caregiver account and link to a monitored individual.</p>
      </div>

      <section className="rounded-xl border border-[#E2E6DF] bg-white p-6">
        <h2 className="text-base font-bold text-[#1A2433]">Link to a Primary User</h2>
        <p className="mt-1 text-sm text-[#526072]">
          Enter the 8-character pairing code generated from the primary user&apos;s CareBeacon mobile app.
        </p>

        {statusMsg && (
          <div className="mt-3 rounded-lg border border-[#99D5C9] bg-[#E8F5F1] px-3.5 py-2.5 text-sm text-[#1B7A6E]">
            {statusMsg}
          </div>
        )}
        {error && (
          <div className="mt-3 rounded-lg border border-[#DC2626] bg-[#FEE2E2] px-3.5 py-2.5 text-sm text-[#B91C1C]">
            {error}
          </div>
        )}

        <form onSubmit={handleRedeem} className="mt-4 flex flex-wrap gap-3">
          <input
            type="text"
            required
            placeholder="e.g. A1B2C3D4"
            value={pairingCode}
            onChange={(e) => setPairingCode(e.target.value)}
            className="w-56 rounded-lg border border-[#E2E6DF] px-3.5 py-2 text-sm uppercase tracking-wider"
          />
          <button
            type="submit"
            disabled={submitting}
            className="rounded-lg bg-[#10233E] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1A355B] disabled:opacity-60"
          >
            {submitting ? "Linking..." : "Link Account"}
          </button>
        </form>
      </section>

      <section className="rounded-xl border border-[#E2E6DF] bg-white p-6">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-[#1A2433]">Active Monitored Users</h2>
          <span className="inline-flex items-center gap-1 rounded-full bg-[#EEF1EC] px-2.5 py-1 text-xs font-semibold text-[#10233E]">
            <Lock className="h-3 w-3" /> Strictly View-Only
          </span>
        </div>
        {links.length === 0 ? (
          <p className="mt-3 text-sm text-[#526072]">No linked primary users yet.</p>
        ) : (
          <ul className="mt-3 divide-y divide-[#E2E6DF]">
            {links.map((l) => (
              <li key={l.id} className="flex items-center justify-between py-3 text-sm">
                <div>
                  <p className="font-semibold text-[#1A2433]">{l.primary_user_name || l.primary_user_id}</p>
                  <p className="text-xs text-[#526072]">Permission: {l.permission} · Code: {l.pairing_code}</p>
                </div>
                <span className="rounded-full bg-[#E8F5F1] px-2.5 py-0.5 text-xs font-semibold text-[#1B7A6E]">
                  Active
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="rounded-xl border border-[#E2E6DF] bg-white p-6">
        <h2 className="text-base font-bold text-[#1A2433]">Account Details</h2>
        <dl className="mt-3 grid grid-cols-1 gap-3 text-sm sm:grid-cols-3">
          <div>
            <dt className="text-xs text-[#526072]">Name</dt>
            <dd className="font-semibold text-[#1A2433]">{user?.full_name}</dd>
          </div>
          <div>
            <dt className="text-xs text-[#526072]">Email</dt>
            <dd className="font-semibold text-[#1A2433]">{user?.email}</dd>
          </div>
          <div>
            <dt className="text-xs text-[#526072]">Role</dt>
            <dd className="font-semibold text-[#1A2433]">{user?.role}</dd>
          </div>
        </dl>
      </section>
    </div>
  );
};
