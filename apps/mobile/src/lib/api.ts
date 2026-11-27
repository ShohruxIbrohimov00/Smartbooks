import { getItem, setItem } from "./storage";
import type { BookDetail, Book, Progress, SessionState, User } from "./types";

const BASE_URL = (process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");
const ACCESS = "sb_access";
const REFRESH = "sb_refresh";

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string | null,
    message: string,
  ) {
    super(message);
  }
}

type Tokens = { access_token: string; refresh_token: string };

let onUnauthorized: (() => void) | null = null;
export function setUnauthorizedHandler(fn: (() => void) | null) {
  onUnauthorized = fn;
}

export async function saveTokens(t: Tokens | null) {
  await setItem(ACCESS, t?.access_token ?? null);
  await setItem(REFRESH, t?.refresh_token ?? null);
}

export async function hasToken() {
  return (await getItem(ACCESS)) !== null;
}

function parseError(status: number, body: unknown): ApiError {
  const detail = (body as { detail?: unknown })?.detail;
  if (typeof detail === "string") return new ApiError(status, null, detail);
  if (detail && typeof detail === "object" && "message" in detail) {
    const d = detail as { code?: string; message: string };
    return new ApiError(status, d.code ?? null, d.message);
  }
  if (Array.isArray(detail)) return new ApiError(status, "validation", "Ma'lumotlar noto'g'ri kiritildi");
  return new ApiError(status, null, "Server bilan bog'lanib bo'lmadi");
}

async function tryRefresh(): Promise<boolean> {
  const refresh = await getItem(REFRESH);
  if (!refresh) return false;
  const r = await fetch(`${BASE_URL}/api/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refresh }),
  });
  if (!r.ok) return false;
  await saveTokens(await r.json());
  return true;
}

async function request<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  const token = await getItem(ACCESS);
  let r: Response;
  try {
    r = await fetch(`${BASE_URL}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...init.headers,
      },
    });
  } catch {
    throw new ApiError(0, "network", "Internetga ulanishni tekshiring");
  }
  if (r.status === 401 && retry && token) {
    if (await tryRefresh()) return request<T>(path, init, false);
    await saveTokens(null);
    onUnauthorized?.();
  }
  const body = r.status === 204 ? null : await r.json().catch(() => null);
  if (!r.ok) throw parseError(r.status, body);
  return body as T;
}

const post = <T>(path: string, data?: unknown) =>
  request<T>(path, { method: "POST", body: data === undefined ? undefined : JSON.stringify(data) });

export const api = {
  login: (phone: string, password: string) => post<Tokens>("/api/auth/login", { phone, password }),
  register: (data: { phone: string; full_name: string; password: string; grade?: number }) =>
    post<Tokens>("/api/auth/register", data),
  me: () => request<User>("/api/auth/me"),
  books: () => request<Book[]>("/api/books"),
  book: (id: number) => request<BookDetail>(`/api/books/${id}`),
  startProblem: (problemId: number) => post<SessionState>(`/api/problems/${problemId}/sessions`),
  answer: (sessionId: number, answer: string) => post<SessionState>(`/api/sessions/${sessionId}/answer`, { answer }),
  help: (sessionId: number) => post<SessionState>(`/api/sessions/${sessionId}/help`),
  progress: () => request<Progress>("/api/progress/me"),
};
