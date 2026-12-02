import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const user = await login(email, password);
      navigate(user.role === "ADMIN" ? "/admin" : "/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed");
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (role: "caregiver" | "admin") => {
    if (role === "caregiver") {
      setEmail("aisyah.rahman@carebeacon.demo");
      setPassword("CareBeacon123!");
    } else {
      setEmail("admin@carebeacon.demo");
      setPassword("AdminBeacon123!");
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F6F7F4] px-4 py-12">
      <div className="w-full max-w-md rounded-2xl border border-[#E2E6DF] bg-white p-8 shadow-sm">
        <div className="mb-6">
          <div className="inline-flex items-center gap-2 rounded-lg bg-[#10233E] px-3 py-1.5 text-sm font-semibold text-white">
            <ShieldCheck className="h-4 w-4 text-[#99D5C9]" />
            <span>CareBeacon Portal</span>
          </div>
          <h1 className="mt-4 text-2xl font-bold text-[#1A2433]">Sign in to CareBeacon</h1>
          <p className="mt-1 text-sm text-[#526072]">
            Remote view-only caregiver monitoring &amp; system administration.
          </p>
        </div>

        {error && (
          <div role="alert" className="mb-4 rounded-lg border border-[#DC2626] bg-[#FEE2E2] px-3.5 py-2.5 text-sm text-[#B91C1C]">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="email" className="block text-sm font-semibold text-[#1A2433]">
              Email Address
            </label>
            <input
              id="email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@example.com"
              className="mt-1 w-full rounded-lg border border-[#E2E6DF] bg-white px-3.5 py-2.5 text-sm text-[#1A2433]"
            />
          </div>

          <div>
            <div className="flex items-center justify-between">
              <label htmlFor="password" className="block text-sm font-semibold text-[#1A2433]">
                Password
              </label>
              <Link to="/forgot-password" className="text-xs font-semibold text-[#10233E] hover:underline">
                Forgot password?
              </Link>
            </div>
            <input
              id="password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#E2E6DF] bg-white px-3.5 py-2.5 text-sm text-[#1A2433]"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-[#10233E] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#1A355B] disabled:opacity-60"
          >
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <div className="mt-6 rounded-lg border border-[#E2E6DF] bg-[#F6F7F4] p-3.5">
          <p className="text-xs font-semibold text-[#1A2433]">Academic Demo Accounts</p>
          <div className="mt-2 flex gap-2">
            <button
              type="button"
              onClick={() => fillDemo("caregiver")}
              className="flex-1 rounded-md border border-[#E2E6DF] bg-white px-2.5 py-1.5 text-xs font-medium text-[#10233E] hover:bg-[#EEF1EC]"
            >
              Demo Caregiver
            </button>
            <button
              type="button"
              onClick={() => fillDemo("admin")}
              className="flex-1 rounded-md border border-[#E2E6DF] bg-white px-2.5 py-1.5 text-xs font-medium text-[#10233E] hover:bg-[#EEF1EC]"
            >
              Demo Admin
            </button>
          </div>
        </div>

        <p className="mt-6 text-center text-sm text-[#526072]">
          New caregiver?{" "}
          <Link to="/register" className="font-semibold text-[#10233E] hover:underline">
            Create a caregiver account
          </Link>
        </p>
      </div>
    </div>
  );
};
