import { getSession } from "../lib/session";
import { logger } from "../lib/logger";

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

  const method = (init?.method ?? "GET").toUpperCase();
  const started = performance.now();

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...authHeaders,
        ...(init?.headers ?? {}),
      },
    });
  } catch (err) {
    const durationMs = Math.round(performance.now() - started);
    logger.error("http_network_error", {
      method,
      path,
      durationMs,
      message: err instanceof Error ? err.message : "network_error",
    });
    throw err;
  }

  const durationMs = Math.round(performance.now() - started);

  if (!response.ok) {
    let message = `HTTP ${response.status}`;
    let code = "request_failed";
    try {
      const body = (await response.json()) as ApiErrorBody & {
        detail?: Array<{ loc?: unknown[]; msg?: string; type?: string }> | string;
      };
      if (body.error?.message) message = body.error.message;
      if (body.error?.code) code = body.error.code;
      if (response.status === 422 && body.detail) {
        code = "validation_error";
        if (typeof body.detail === "string") {
          message = body.detail;
        } else if (Array.isArray(body.detail)) {
          message = body.detail
            .map((d) => {
              const loc = Array.isArray(d.loc) ? d.loc.slice(1).join(".") : "";
              return loc ? `${loc}: ${d.msg ?? d.type}` : (d.msg ?? d.type ?? "invalid");
            })
            .join("; ");
        }
      }
    } catch {
      /* ignore parse errors */
    }
    const level = response.status >= 500 ? "ERROR" : "WARN";
    logger[level === "ERROR" ? "error" : "warn"]("http_response_error", {
      method,
      path,
      status: response.status,
      code,
      durationMs,
    });
    throw new Error(`${code}: ${message}`);
  }

  logger.info("http_request", {
    method,
    path,
    status: response.status,
    durationMs,
  });

  return (await response.json()) as T;
}
