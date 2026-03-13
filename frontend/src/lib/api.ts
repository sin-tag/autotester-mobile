import { useAuthStore, type AuthUser } from "@/lib/auth";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8026/api/v1";

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init?.headers as Record<string, string>),
  };

  // Inject auth token if available
  const token = useAuthStore.getState().accessToken;
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });

  // Handle 401 - try refresh
  if (res.status === 401 && token) {
    const refreshToken = useAuthStore.getState().refreshToken;
    if (refreshToken) {
      try {
        const refreshRes = await fetch(`${API_BASE}/auth/refresh?refresh_token=${encodeURIComponent(refreshToken)}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
        });
        if (refreshRes.ok) {
          const data = await refreshRes.json();
          useAuthStore.getState().setAccessToken(data.access_token);
          headers["Authorization"] = `Bearer ${data.access_token}`;
          const retryRes = await fetch(`${API_BASE}${path}`, { ...init, headers });
          if (!retryRes.ok) {
            const body = await retryRes.text();
            throw new Error(`API ${retryRes.status}: ${body}`);
          }
          return retryRes.json();
        }
      } catch {
        // Refresh failed, logout
      }
      useAuthStore.getState().logout();
    }
  }

  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json();
}

// --- Types ---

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

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: AuthUser;
}

export interface ChatSession {
  id: string;
  user_id: string;
  team_id: string | null;
  device_serial: string;
  llm_provider_id: string;
  title: string;
  status: "active" | "completed" | "failed" | "cancelled";
  app_package: string | null;
  total_cost_usd: number;
  created_at: string;
  updated_at: string;
}

export interface TaskStep {
  order: number;
  description: string;
  action_type: string | null;
  action_args: Record<string, unknown> | null;
  status: "pending" | "running" | "completed" | "failed" | "skipped";
  screenshot_before: string | null;
  screenshot_after: string | null;
  ai_observation: string | null;
  error: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  task_list: TaskStep[] | null;
  screenshots: string[];
  cost_usd: number;
  created_at: string;
}

export interface Team {
  id: string;
  name: string;
  description: string;
  owner_id: string;
  members: Array<{
    user_id: string;
    username?: string;
    email?: string;
    role: "owner" | "admin" | "member" | "viewer";
    joined_at: string;
  }>;
  invite_code: string | null;
  created_at: string;
}

export interface LLMProvider {
  id: string;
  name: string;
  provider: string;
  text_model: string;
  vision_model: string;
  is_default: boolean;
  is_active: boolean;
}

// --- API ---

export const api = {
  // Auth
  auth: {
    register: (data: { email: string; username: string; password: string; full_name?: string }) =>
      apiFetch<AuthUser>("/auth/register", { method: "POST", body: JSON.stringify(data) }),
    login: (data: { email: string; password: string }) =>
      apiFetch<LoginResponse>("/auth/login", { method: "POST", body: JSON.stringify(data) }),
    me: () => apiFetch<AuthUser>("/auth/me"),
    updateMe: (data: { full_name?: string; avatar_url?: string }) =>
      apiFetch<AuthUser>("/auth/me", { method: "PUT", body: JSON.stringify(data) }),
    changePassword: (data: { current_password: string; new_password: string }) =>
      apiFetch<{ message: string }>("/auth/change-password", { method: "POST", body: JSON.stringify(data) }),
  },

  // System
  system: {
    status: () => apiFetch<SystemStatus>("/system/status"),
    health: () => apiFetch<{ status: string }>("/system/health"),
  },

  // Chat
  chat: {
    listSessions: () => apiFetch<ChatSession[]>("/chat/sessions"),
    createSession: (data: { device_serial: string; llm_provider_id: string; app_package?: string }) =>
      apiFetch<ChatSession>("/chat/sessions", { method: "POST", body: JSON.stringify(data) }),
    getSession: (id: string) => apiFetch<{ session: ChatSession; messages: ChatMessage[] }>(`/chat/sessions/${id}`),
    deleteSession: (id: string) => apiFetch<void>(`/chat/sessions/${id}`, { method: "DELETE" }),
    sendMessage: (sessionId: string, content: string) =>
      apiFetch<{ message_id: string }>(`/chat/sessions/${sessionId}/messages`, {
        method: "POST",
        body: JSON.stringify({ content }),
      }),
    cancelExecution: (sessionId: string) =>
      apiFetch<void>(`/chat/sessions/${sessionId}/cancel`, { method: "POST" }),
  },

  // Teams
  teams: {
    list: () => apiFetch<Team[]>("/teams"),
    create: (data: { name: string; description?: string }) =>
      apiFetch<Team>("/teams", { method: "POST", body: JSON.stringify(data) }),
    get: (id: string) => apiFetch<Team>(`/teams/${id}`),
    update: (id: string, data: { name?: string; description?: string }) =>
      apiFetch<Team>(`/teams/${id}`, { method: "PUT", body: JSON.stringify(data) }),
    delete: (id: string) => apiFetch<void>(`/teams/${id}`, { method: "DELETE" }),
    generateInvite: (id: string) => apiFetch<{ invite_code: string }>(`/teams/${id}/invite`, { method: "POST" }),
    join: (invite_code: string) =>
      apiFetch<Team>("/teams/join", { method: "POST", body: JSON.stringify({ invite_code }) }),
    updateMemberRole: (teamId: string, userId: string, role: string) =>
      apiFetch<void>(`/teams/${teamId}/members/${userId}`, { method: "PUT", body: JSON.stringify({ role }) }),
    removeMember: (teamId: string, userId: string) =>
      apiFetch<void>(`/teams/${teamId}/members/${userId}`, { method: "DELETE" }),
  },

  // LLM Config
  llmConfig: {
    list: () => apiFetch<LLMProvider[]>("/llm-config"),
  },

  // Devices
  devices: {
    refresh: () => apiFetch<void>("/devices/refresh", { method: "POST" }),
  },
};
