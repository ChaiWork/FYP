import React, { useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch } from "../services/api";

export const ForgotPasswordPage: React.FC = () => {
  const [email, setEmail] = useState("");
  const [resetCode, setResetCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [step, setStep] = useState<"request" | "reset" | "done">("request");
  const [info, setInfo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const res = await apiFetch<{ message: string; demo_reset_code?: string }>("/api/v1/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setInfo(
        res.demo_reset_code
          ? `${res.message} Demo reset code: ${res.demo_reset_code}`
          : res.message
      );
      setStep("reset");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiFetch("/api/v1/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ reset_code: resetCode, new_password: newPassword }),
      });
      setStep("done");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed");
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F6F7F4] px-4 py-12">
      <div className="w-full max-w-md rounded-2xl border border-[#E2E6DF] bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-bold text-[#1A2433]">Reset Password</h1>

        {info && (
          <div className="mt-4 rounded-lg border border-[#99D5C9] bg-[#E8F5F1] px-3.5 py-2.5 text-sm text-[#1B7A6E]">
            {info}
          </div>
        )}
        {error && (
          <div className="mt-4 rounded-lg border border-[#DC2626] bg-[#FEE2E2] px-3.5 py-2.5 text-sm text-[#B91C1C]">
            {error}
          </div>
        )}

        {step === "request" && (
          <form onSubmit={handleRequest} className="mt-6 space-y-4">
            <div>
              <label htmlFor="fp-email" className="block text-sm font-semibold text-[#1A2433]">
                Account Email
              </label>
              <input
                id="fp-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full rounded-lg border border-[#E2E6DF] px-3.5 py-2.5 text-sm"
              />
            </div>
            <button type="submit" className="w-full rounded-lg bg-[#10233E] px-4 py-2.5 text-sm font-semibold text-white">
              Send Reset Code
            </button>
          </form>
        )}

        {step === "reset" && (
          <form onSubmit={handleReset} className="mt-6 space-y-4">
            <div>
              <label htmlFor="fp-code" className="block text-sm font-semibold text-[#1A2433]">
                Reset Code
              </label>
              <input
                id="fp-code"
                type="text"
                required
                value={resetCode}
                onChange={(e) => setResetCode(e.target.value)}
                className="mt-1 w-full rounded-lg border border-[#E2E6DF] px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <label htmlFor="fp-new" className="block text-sm font-semibold text-[#1A2433]">
                New Password
              </label>
              <input
                id="fp-new"
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="mt-1 w-full rounded-lg border border-[#E2E6DF] px-3.5 py-2.5 text-sm"
              />
            </div>
            <button type="submit" className="w-full rounded-lg bg-[#10233E] px-4 py-2.5 text-sm font-semibold text-white">
              Update Password
            </button>
          </form>
        )}

        {step === "done" && (
          <div className="mt-6 space-y-4">
            <p className="text-sm text-[#1B7A6E]">Your password has been updated.</p>
            <Link
              to="/login"
              className="block w-full rounded-lg bg-[#10233E] px-4 py-2.5 text-center text-sm font-semibold text-white"
            >
              Return to Sign In
            </Link>
          </div>
        )}

        <p className="mt-6 text-center text-sm text-[#526072]">
          <Link to="/login" className="font-semibold text-[#10233E] hover:underline">
            Back to Sign In
          </Link>
        </p>
      </div>
    </div>
  );
};
