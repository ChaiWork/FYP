import React from "react";

export const DashboardSkeleton: React.FC = () => (
  <div className="space-y-6 animate-pulse">
    <div className="h-28 rounded-xl border border-[#E2E6DF] bg-white" />
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {Array.from({ length: 6 }).map((_, i) => (
        <div key={i} className="h-44 rounded-xl border border-[#E2E6DF] bg-white" />
      ))}
    </div>
    <div className="h-72 rounded-xl border border-[#E2E6DF] bg-white" />
  </div>
);
