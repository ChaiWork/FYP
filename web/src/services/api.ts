const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

function getAccessToken(): string | null {
  return localStorage.getItem("cb_access_token");
}

function getRefreshToken(): string | null {
  return localStorage.getItem("cb_refresh_token");
}

export function setTokens(access: string, refresh: string) {
  localStorage.setItem("cb_access_token", access);
  localStorage.setItem("cb_refresh_token", refresh);
}

export function clearTokens() {
  localStorage.removeItem("cb_access_token");
  localStorage.removeItem("cb_refresh_token");
}

async function refreshSession(): Promise<boolean> {
  const refresh = getRefreshToken();
  if (!refresh) return false;
  try {
    const res = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refresh }),
    });
    if (!res.ok) return false;
    const data = await res.json();
    setTokens(data.access_token, data.refresh_token);
    return true;
  } catch {
    return false;
  }
}

export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getAccessToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  let res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 401 && (await refreshSession())) {
    const newToken = getAccessToken();
    if (newToken) headers["Authorization"] = `Bearer ${newToken}`;
    res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  }

  if (!res.ok) {
    const errBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errBody.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

export async function downloadPdfReport(reportId: string): Promise<Blob> {
  const token = getAccessToken();
  const res = await fetch(`${API_BASE}/api/v1/reports/${reportId}/download`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    throw new Error("Failed to download PDF report");
  }
  return res.blob();
}
