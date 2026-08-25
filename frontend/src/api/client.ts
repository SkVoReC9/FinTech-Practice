import { getSession } from "../lib/session";

export const API_BASE =
  import.meta.env.VITE_API_BASE ?? "http://localhost:8080";

export type ApiErrorBody = {
  error?: { code?: string; message?: string };
};

export async function apiFetch<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const session = getSession();
  const authHeaders: Record<string, string> = {};
  // Forward-compatible: attach Bearer when JWT lands in accessToken
  if (session?.accessToken) {
    authHeaders.Authorization = `Bearer ${session.accessToken}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders,
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    let message = `HTTP ${response.status}`;
    let code = "request_failed";
    try {
      const body = (await response.json()) as ApiErrorBody;
      if (body.error?.message) message = body.error.message;
      if (body.error?.code) code = body.error.code;
    } catch {
      /* ignore parse errors */
    }
    throw new Error(`${code}: ${message}`);
  }

  return (await response.json()) as T;
}
