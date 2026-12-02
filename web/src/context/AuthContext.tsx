import React, { createContext, useContext, useEffect, useState } from "react";
import { apiFetch, clearTokens, setTokens } from "../services/api";
import { CaregiverLink, User } from "../types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  links: CaregiverLink[];
  selectedPrimaryId: string | null;
  setSelectedPrimaryId: (id: string) => void;
  refreshLinks: () => Promise<void>;
  login: (email: string, password: string) => Promise<User>;
  register: (fullName: string, email: string, password: string) => Promise<User>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [links, setLinks] = useState<CaregiverLink[]>([]);
  const [selectedPrimaryId, setSelectedPrimaryId] = useState<string | null>(null);

  const refreshLinks = async () => {
    try {
      const data = await apiFetch<CaregiverLink[]>("/api/v1/caregiver/links");
      setLinks(data);
      if (data.length > 0 && !selectedPrimaryId) {
        setSelectedPrimaryId(data[0].primary_user_id);
      }
    } catch {
      setLinks([]);
    }
  };

  useEffect(() => {
    const init = async () => {
      const token = localStorage.getItem("cb_access_token");
      if (!token) {
        setLoading(false);
        return;
      }
      try {
        const me = await apiFetch<User>("/api/v1/auth/me");
        setUser(me);
        if (me.role === "CAREGIVER") {
          await refreshLinks();
        }
      } catch {
        clearTokens();
      } finally {
        setLoading(false);
      }
    };
    init();
  }, []);

  const login = async (email: string, password: string): Promise<User> => {
    const res = await apiFetch<{ access_token: string; refresh_token: string; user: User }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setTokens(res.access_token, res.refresh_token);
    setUser(res.user);
    if (res.user.role === "CAREGIVER") {
      const data = await apiFetch<CaregiverLink[]>("/api/v1/caregiver/links");
      setLinks(data);
      if (data.length > 0) setSelectedPrimaryId(data[0].primary_user_id);
    }
    return res.user;
  };

  const register = async (fullName: string, email: string, password: string): Promise<User> => {
    const res = await apiFetch<{ access_token: string; refresh_token: string; user: User }>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ full_name: fullName, email, password, role: "CAREGIVER" }),
    });
    setTokens(res.access_token, res.refresh_token);
    setUser(res.user);
    setLinks([]);
    return res.user;
  };

  const logout = async () => {
    const refresh = localStorage.getItem("cb_refresh_token");
    if (refresh) {
      try {
        await apiFetch("/api/v1/auth/logout", {
          method: "POST",
          body: JSON.stringify({ refresh_token: refresh }),
        });
      } catch {
        // ignore
      }
    }
    clearTokens();
    setUser(null);
    setLinks([]);
    setSelectedPrimaryId(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        links,
        selectedPrimaryId,
        setSelectedPrimaryId,
        refreshLinks,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
