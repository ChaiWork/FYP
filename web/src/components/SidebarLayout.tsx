import React, { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  Activity,
  Bell,
  FileText,
  LayoutDashboard,
  Lock,
  LogOut,
  Menu,
  Server,
  Settings,
  ShieldAlert,
  TrendingUp,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const CAREGIVER_NAV = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/monitoring", label: "Health Monitoring", icon: Activity },
  { to: "/trends", label: "Health Trends", icon: TrendingUp },
  { to: "/risk", label: "Risk Assessments", icon: ShieldAlert },
  { to: "/alerts", label: "Alerts & Notifications", icon: Bell },
  { to: "/reports", label: "Health Reports", icon: FileText },
  { to: "/settings", label: "Profile & Settings", icon: Settings },
];

const ADMIN_NAV = [{ to: "/admin", label: "System Console", icon: Server }];

export const SidebarLayout: React.FC = () => {
  const { user, links, selectedPrimaryId, setSelectedPrimaryId, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems = user?.role === "ADMIN" ? ADMIN_NAV : CAREGIVER_NAV;

  const sidebarContent = (
    <div className="flex h-full flex-col bg-[#10233E] text-white">
      <div className="flex items-center justify-between border-b border-white/10 px-5 py-5">
        <div>
          <span className="text-lg font-bold tracking-tight">CareBeacon</span>
          <p className="text-xs text-slate-300">
            {user?.role === "ADMIN" ? "System Administration" : "Caregiver Portal"}
          </p>
        </div>
        <button
          onClick={() => setMobileOpen(false)}
          className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 lg:hidden"
          aria-label="Close navigation"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      {user?.role === "CAREGIVER" && (
        <div className="border-b border-white/10 px-4 py-3">
          <div className="flex items-center gap-1.5 text-xs font-medium text-slate-300">
            <Lock className="h-3.5 w-3.5 text-[#99D5C9]" aria-hidden="true" />
            <span>Strictly View-Only Access</span>
          </div>
          {links.length > 0 && (
            <div className="mt-2">
              <label htmlFor="monitored-user-select" className="sr-only">
                Monitored Individual
              </label>
              <select
                id="monitored-user-select"
                value={selectedPrimaryId || ""}
                onChange={(e) => setSelectedPrimaryId(e.target.value)}
                className="w-full rounded-lg border border-white/20 bg-[#1A355B] px-2.5 py-1.5 text-sm text-white"
              >
                {links.map((l) => (
                  <option key={l.id} value={l.primary_user_id}>
                    {l.primary_user_name || l.primary_user_id.slice(0, 8)}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
      )}

      <nav className="flex-1 space-y-1 px-3 py-4" aria-label="Main navigation">
        {navItems.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors duration-150 ${
                isActive ? "bg-white text-[#10233E]" : "text-slate-200 hover:bg-white/10"
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-white/10 p-4">
        <div className="mb-3">
          <p className="truncate text-sm font-semibold">{user?.full_name}</p>
          <p className="truncate text-xs text-slate-300">{user?.email}</p>
        </div>
        <button
          onClick={logout}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/20 px-3 py-2 text-sm font-medium text-white transition-colors hover:bg-white/10"
        >
          <LogOut className="h-4 w-4" />
          <span>Sign Out</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F6F7F4]">
      {/* Desktop sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/40" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-64">{sidebarContent}</aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-[#E2E6DF] bg-white px-4 py-3 lg:hidden">
          <button
            onClick={() => setMobileOpen(true)}
            className="rounded-lg border border-[#E2E6DF] p-2 text-[#1A2433]"
            aria-label="Open navigation"
          >
            <Menu className="h-5 w-5" />
          </button>
          <span className="text-base font-bold text-[#10233E]">CareBeacon</span>
          <div className="w-9" />
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
