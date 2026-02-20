const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json();
}

export interface SystemStatus {
  os: {
    system: string;
    release: string;
    version: string;
    machine: string;
    python_version: string;
  };
  adb: {
    installed: boolean;
    path: string | null;
    version: string | null;
    error: string | null;
  };
  devices: Array<{
    serial: string;
    state: string;
    model: string | null;
    device: string | null;
    is_emulator: boolean;
  }>;
}

export const api = {
  system: {
    status: () => apiFetch<SystemStatus>("/system/status"),
    health: () => apiFetch<{ status: string }>("/system/health"),
  },
};
