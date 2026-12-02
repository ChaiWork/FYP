import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { SidebarLayout } from "./components/SidebarLayout";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AdminConsolePage } from "./pages/AdminConsolePage";
import { AlertsPage } from "./pages/AlertsPage";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { HealthMonitoringPage } from "./pages/HealthMonitoringPage";
import { HealthTrendsPage } from "./pages/HealthTrendsPage";
import { LoginPage } from "./pages/LoginPage";
import { OverviewPage } from "./pages/OverviewPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ReportsPage } from "./pages/ReportsPage";
import { RiskAssessmentsPage } from "./pages/RiskAssessmentsPage";
import { SettingsPage } from "./pages/SettingsPage";

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="flex min-h-screen items-center justify-center bg-[#F6F7F4] text-sm text-[#526072]">Loading CareBeacon...</div>;
  }
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <SidebarLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<OverviewPage />} />
            <Route path="monitoring" element={<HealthMonitoringPage />} />
            <Route path="trends" element={<HealthTrendsPage />} />
            <Route path="risk" element={<RiskAssessmentsPage />} />
            <Route path="alerts" element={<AlertsPage />} />
            <Route path="reports" element={<ReportsPage />} />
            <Route path="settings" element={<SettingsPage />} />
            <Route path="admin" element={<AdminConsolePage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
