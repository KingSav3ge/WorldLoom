import { storage } from "@/src/utils/storage";

export const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;
const BASE = `${BACKEND_URL}/api`;
export const TOKEN_KEY = "auth_token";
const REFRESH_KEY = "refresh_token";

let token: string | null = null;
let refreshToken: string | null = null;

// True when the phone holds a sign-in; the access token may have run out, the refresh token renews it.
export async function loadTokens() {
  token = (await storage.secureGet(TOKEN_KEY, null)) as string | null;
  refreshToken = (await storage.secureGet(REFRESH_KEY, null)) as string | null;
  return !!(token || refreshToken);
}

export async function saveTokens(access: string | null, refresh: string | null) {
  token = access;
  refreshToken = refresh;
  if (access) await storage.secureSet(TOKEN_KEY, access);
  else await storage.secureRemove(TOKEN_KEY);
  if (refresh) await storage.secureSet(REFRESH_KEY, refresh);
  else await storage.secureRemove(REFRESH_KEY);
}

export const currentRefreshToken = () => refreshToken;

// S!gnT!de: this header makes sign-in answer with a refresh token in the body (browsers get a cookie instead).
const authHeaders = () => ({ "X-SignTide-Client": "mobile", ...(token ? { Authorization: `Bearer ${token}` } : {}) });

let refreshing: Promise<boolean> | null = null;

// A refresh token works once, so every request that meets a 401 waits on the same exchange.
function refreshSession(): Promise<boolean> {
  if (!refreshToken) return Promise.resolve(false);
  refreshing ??= (async () => {
    try {
      const res = await fetch(`${BASE}/signtide/token/refresh`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (res.status === 401) await saveTokens(null, null);
      if (!res.ok) return false;
      const data = await res.json();
      await saveTokens(data.token, data.refresh_token);
      return true;
    } catch {
      return false; // offline: keep the sign-in and let the request report "no reply"
    } finally {
      refreshing = null;
    }
  })();
  return refreshing;
}

// One request, renewed and sent again once if the access token has run out.
async function send(path: string, init: () => RequestInit, timeout: number): Promise<Response> {
  const once = async () => {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), timeout);
    try {
      return await fetch(`${BASE}${path}`, { ...init(), signal: ctrl.signal });
    } catch {
      throw new ApiError("No reply from the server. Check your connection and try again.", 0);
    } finally {
      clearTimeout(timer);
    }
  };
  const res = await once();
  const signingIn = /^\/(auth\/(login|register)|signtide\/)/.test(path);
  return res.status === 401 && !signingIn && (await refreshSession()) ? once() : res;
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

type Opts = { method?: string; body?: unknown; params?: Record<string, string | number | undefined>; timeout?: number };

export async function api<T = any>(path: string, opts: Opts = {}): Promise<T> {
  const { method = "GET", body, params, timeout = 60000 } = opts;
  const qs = params
    ? "?" + Object.entries(params).filter(([, v]) => v !== undefined && v !== "").map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`).join("&")
    : "";
  const res = await send(`${path}${qs}`, () => ({
    method,
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: body === undefined ? undefined : JSON.stringify(body),
  }), timeout);
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const d = data?.detail;
    const msg = typeof d === "string" ? d : Array.isArray(d) ? d.map((x: any) => x.msg).join(", ") : "Something went wrong";
    throw new ApiError(msg, res.status);
  }
  return data as T;
}

// Multipart upload (for example a voice recording); the browser or RN sets the boundary header.
export async function upload<T = any>(path: string, form: FormData, timeout = 90000): Promise<T> {
  const res = await send(path, () => ({ method: "POST", headers: authHeaders(), body: form }), timeout);
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(typeof data?.detail === "string" ? data.detail : "Something went wrong", res.status);
  return data as T;
}

export const errMsg = (e: unknown, fallback = "Something went wrong") => (e instanceof Error && e.message ? e.message : fallback);

export const fileUrl = (path?: string | null) => (path ? `${BACKEND_URL}${path}` : null);

export const newRid = () => `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 12)}`.replace(/[^A-Za-z0-9_-]/g, "");

// Small JSON helpers over the shared key-value storage (drafts and pending requests).
export const readLocal = async <T,>(k: string): Promise<T | null> => {
  const raw = (await storage.getItem(k, null)) as string | null;
  if (!raw) return null;
  try { return JSON.parse(raw) as T; } catch { return null; }
};
export const writeLocal = (k: string, v: unknown) => (v == null ? storage.removeItem(k) : storage.setItem(k, JSON.stringify(v)));

export const elapsedLabel = (s?: number | null) => {
  if (s == null) return "";
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
  return [h && `${h} h`, m && `${m} min`, r && `${r} s`].filter(Boolean).join(" ") || "0 s";
};

export const STATUS_LABEL: Record<string, string> = {
  completed_successfully: "Engine result",
  completed_unsuccessfully: "Engine result · not achieved",
  declared_not_resolved: "Recorded intent · unresolved",
  testimony: "Testimony",
  established: "Established",
};

// Some engine records (such as the civil date) arrive as JSON; show them as plain "key: value" lines.
export const readable = (text: unknown) => {
  if (typeof text !== "string" || !text.trim().startsWith("{")) return String(text ?? "");
  try {
    const obj = JSON.parse(text);
    return Object.entries(obj).map(([k, v]) => `${k.replace(/_/g, " ")}: ${typeof v === "object" ? JSON.stringify(v) : v}`).join("\n");
  } catch { return text; }
};
