import React, { useEffect, useState } from "react";
import { Shield } from "lucide-react";
import { apiFetch } from "../services/api";
import { AuditLogItem, SystemHealth } from "../types";

interface AdminUserRow {
  id: string;
  full_name: string;
  email: string;
  role: string;
  account_status: string;
  created_at: string;
}

export const AdminConsolePage: React.FC = () => {
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [users, setUsers] = useState<AdminUserRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadAdmin = async () => {
    try {
      const [h, l, u] = await Promise.all([
        apiFetch<SystemHealth>("/api/v1/admin/system-health"),
        apiFetch<AuditLogItem[]>("/api/v1/admin/audit-logs?limit=40"),
        apiFetch<AdminUserRow[]>("/api/v1/admin/users"),
      ]);
      setHealth(h);
      setLogs(l);
      setUsers(u);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load admin console");
    }
  };

  useEffect(() => {
    loadAdmin();
  }, []);

  const toggleLock = async (u: AdminUserRow) => {
    const next = u.account_status === "ACTIVE" ? "LOCKED" : "ACTIVE";
    await apiFetch(`/api/v1/admin/users/${u.id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ account_status: next }),
    });
    await loadAdmin();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#1A2433]">System Administration Console</h1>
          <p className="text-sm text-[#526072]">
            Non-PHI technical health, pgvector status, account access support, and security audit logs.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-[#99D5C9] bg-[#E8F5F1] px-3 py-1 text-xs font-semibold text-[#1B7A6E]">
          <Shield className="h-3.5 w-3.5" /> Zero PHI Access Enforced
        </span>
      </div>

      {error && (
        <div className="rounded-lg border border-[#DC2626] bg-[#FEE2E2] px-4 py-2.5 text-sm text-[#B91C1C]">
          {error}
        </div>
      )}

      {health && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-[#E2E6DF] bg-white p-4">
            <p className="text-xs text-[#526072]">Backend Status</p>
            <p className="mt-1 text-lg font-bold text-[#1B7A6E] capitalize">{health.status}</p>
            <p className="mt-1 text-xs text-[#526072] tabular-nums">Uptime: {health.uptime_seconds}s</p>
          </div>
          <div className="rounded-xl border border-[#E2E6DF] bg-white p-4">
            <p className="text-xs text-[#526072]">PostgreSQL Database</p>
            <p className="mt-1 text-lg font-bold text-[#1A2433] capitalize">{health.database_status}</p>
          </div>
          <div className="rounded-xl border border-[#E2E6DF] bg-white p-4">
            <p className="text-xs text-[#526072]">pgvector Index</p>
            <p className="mt-1 text-sm font-bold text-[#1A2433]">{health.pgvector_status}</p>
            <p className="mt-1 text-xs text-[#526072] tabular-nums">Indexed docs: {health.vector_document_count}</p>
          </div>
          <div className="rounded-xl border border-[#E2E6DF] bg-white p-4">
            <p className="text-xs text-[#526072]">PHI Isolation</p>
            <p className="mt-1 text-lg font-bold text-[#1B7A6E]">{health.phi_exposed ? "Exposed" : "Protected"}</p>
          </div>
        </div>
      )}

      <section className="rounded-xl border border-[#E2E6DF] bg-white p-5">
        <h2 className="mb-3 text-base font-bold text-[#1A2433]">Account Access Support (No Health Data)</h2>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-[#E2E6DF] text-left text-sm">
            <thead className="bg-[#EEF1EC] text-xs font-semibold uppercase text-[#526072]">
              <tr>
                <th className="px-3 py-2">Name</th>
                <th className="px-3 py-2">Email</th>
                <th className="px-3 py-2">Role</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E6DF]">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-3 py-2 font-medium">{u.full_name}</td>
                  <td className="px-3 py-2 text-[#526072]">{u.email}</td>
                  <td className="px-3 py-2 text-xs font-semibold">{u.role}</td>
                  <td className="px-3 py-2 text-xs font-semibold">{u.account_status}</td>
                  <td className="px-3 py-2">
                    {u.role !== "ADMIN" && (
                      <button
                        onClick={() => toggleLock(u)}
                        className="rounded border border-[#E2E6DF] px-2.5 py-1 text-xs font-semibold text-[#10233E] hover:bg-[#EEF1EC]"
                      >
                        {u.account_status === "ACTIVE" ? "Lock Account" : "Unlock Account"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="rounded-xl border border-[#E2E6DF] bg-white p-5">
        <h2 className="mb-3 text-base font-bold text-[#1A2433]">Anonymized Security Audit Logs</h2>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-[#E2E6DF] text-left text-xs">
            <thead className="bg-[#EEF1EC] font-semibold uppercase text-[#526072]">
              <tr>
                <th className="px-3 py-2">Timestamp</th>
                <th className="px-3 py-2">Event</th>
                <th className="px-3 py-2">Actor ID</th>
                <th className="px-3 py-2">Metadata</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E6DF] tabular-nums">
              {logs.map((log) => (
                <tr key={log.id}>
                  <td className="px-3 py-2 text-[#526072]">{new Date(log.timestamp).toLocaleString("en-MY")}</td>
                  <td className="px-3 py-2 font-semibold text-[#1A2433]">{log.event_type}</td>
                  <td className="px-3 py-2 text-[#526072]">{log.actor_id ? log.actor_id.slice(0, 8) : "system"}</td>
                  <td className="px-3 py-2 text-[#526072]">{JSON.stringify(log.metadata)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
};
