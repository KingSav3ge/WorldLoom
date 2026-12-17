import { storage } from "@/src/utils/storage";

export const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;
const BASE = `${BACKEND_URL}/api`;
export const TOKEN_KEY = "auth_token";

let token: string | null = null;
// Read the saved token once, at import, and make every request wait for it. Screens opened
// straight from a link (e.g. /campaigns after a reload) otherwise query before it is read.
const tokenReady: Promise<string | null> = storage.secureGet(TOKEN_KEY, null).then((t) => (token = (t as string | null) ?? null)).catch(() => null);

export async function loadToken() {
  await tokenReady;
  return token;
}

export async function saveToken(t: string | null) {
  token = t;
  if (t) await storage.secureSet(TOKEN_KEY, t);
  else await storage.secureRemove(TOKEN_KEY);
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
  await tokenReady;
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeout);
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}${qs}`, {
      method,
      headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: ctrl.signal,
    });
  } catch {
    throw new ApiError("No reply from the server. Check your connection and try again.", 0);
  } finally {
    clearTimeout(timer);
  }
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
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeout);
  let res: Response;
  await tokenReady;
  try {
    res = await fetch(`${BASE}${path}`, { method: "POST", headers: token ? { Authorization: `Bearer ${token}` } : {}, body: form, signal: ctrl.signal });
  } catch {
    throw new ApiError("No reply from the server. Check your connection and try again.", 0);
  } finally {
    clearTimeout(timer);
  }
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
