import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await register(fullName, email, password);
      navigate("/settings");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F6F7F4] px-4 py-12">
      <div className="w-full max-w-md rounded-2xl border border-[#E2E6DF] bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-bold text-[#1A2433]">Register as Designated Caregiver</h1>
        <p className="mt-1 text-sm text-[#526072]">
          Caregiver accounts hold strictly view-only access after redeeming a primary user&apos;s pairing code.
        </p>

        {error && (
          <div role="alert" className="mt-4 rounded-lg border border-[#DC2626] bg-[#FEE2E2] px-3.5 py-2.5 text-sm text-[#B91C1C]">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label htmlFor="fullName" className="block text-sm font-semibold text-[#1A2433]">
              Full Name
            </label>
            <input
              id="fullName"
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#E2E6DF] px-3.5 py-2.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="regEmail" className="block text-sm font-semibold text-[#1A2433]">
              Email Address
            </label>
            <input
              id="regEmail"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#E2E6DF] px-3.5 py-2.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="regPassword" className="block text-sm font-semibold text-[#1A2433]">
              Password (min. 8 characters)
            </label>
            <input
              id="regPassword"
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#E2E6DF] px-3.5 py-2.5 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-[#10233E] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#1A355B] disabled:opacity-60"
          >
            {submitting ? "Creating account..." : "Create Caregiver Account"}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-[#526072]">
          Already registered?{" "}
          <Link to="/login" className="font-semibold text-[#10233E] hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
};
