import { API_BASE, apiFetch, type ApiErrorBody } from "./client";
import { getSession } from "../lib/session";
import { logger } from "../lib/logger";

export type ClarificationType =
  | "WORK_PROOF"
  | "NDFL_2"
  | "OBLIGATIONS"
  | "COLLATERAL_EGRN";

export type ApplicationCreate = {
  client_id: string;
  product_id: string;
  amount: string;
  term: number;
  car_condition?: "NEW" | "USED" | "ANY" | null;
  insurance_osago?: boolean | null;
  insurance_kasko?: boolean | null;
  grace_period?: boolean | null;
  property_amount?: string | null;
  down_payment?: string | null;
  property_kind?: "SECONDARY" | "NEWBUILD" | null;
};

export type StatusEvent = {
  id: string;
  from_status: string | null;
  to_status: string;
  at: string;
  note: string | null;
};

export type ClarificationFile = {
  id: string;
  role: string;
  original_name: string;
  content_type: string | null;
  uploaded_at: string;
};

export type ApplicationOut = {
  id: string;
  client_id: string;
  product_id: string;
  amount: string;
  term: number;
  status: string;
  annual_rate?: string | null;
  future_monthly?: string | null;
  decision_reasons?: string[];
  documents_due_at?: string | null;
  documents_provided?: boolean;
  car_condition?: "NEW" | "USED" | "ANY" | null;
  insurance_osago?: boolean | null;
  insurance_kasko?: boolean | null;
  grace_period?: boolean | null;
  property_amount?: string | null;
  down_payment?: string | null;
  property_kind?: "SECONDARY" | "NEWBUILD" | null;
  stage_due_at?: string | null;
  clarification_type?: ClarificationType | null;
  clarification_message?: string | null;
  clarification_satisfied?: boolean;
  clarification_monthly_payments?: string | null;
  clarification_obligations_count?: number | null;
  created_at?: string | null;
  events?: StatusEvent[];
  clarification_files?: ClarificationFile[];
};

export function createApplication(
  payload: ApplicationCreate,
): Promise<ApplicationOut> {
  return apiFetch<ApplicationOut>("/applications", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function submitApplication(id: string): Promise<ApplicationOut> {
  return apiFetch<ApplicationOut>(`/applications/${id}/submit`, {
    method: "POST",
  });
}

export function getApplication(id: string): Promise<ApplicationOut> {
  return apiFetch<ApplicationOut>(`/applications/${id}`);
}

export function listUserApplications(userId: string): Promise<ApplicationOut[]> {
  return apiFetch<ApplicationOut[]>(`/users/${userId}/applications`);
}

export function confirmDocuments(id: string): Promise<ApplicationOut> {
  return apiFetch<ApplicationOut>(`/applications/${id}/documents/confirm`, {
    method: "POST",
  });
}

export function declineDocuments(id: string): Promise<ApplicationOut> {
  return apiFetch<ApplicationOut>(`/applications/${id}/documents/decline`, {
    method: "POST",
  });
}

export function submitObligationsClarification(
  id: string,
  payload: { monthly_payments: string; obligations_count: number },
): Promise<ApplicationOut> {
  return apiFetch<ApplicationOut>(`/applications/${id}/clarification/obligations`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

async function multipartFetch(
  path: string,
  form: FormData,
): Promise<ApplicationOut> {
  const session = getSession();
  const authHeaders: Record<string, string> = {};
  if (session?.accessToken) {
    authHeaders.Authorization = `Bearer ${session.accessToken}`;
  }
  const started = performance.now();
  const response = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: authHeaders,
    body: form,
  });
  const durationMs = Math.round(performance.now() - started);
  if (!response.ok) {
    let message = `HTTP ${response.status}`;
    let code = "request_failed";
    try {
      const body = (await response.json()) as ApiErrorBody;
      if (body.error?.message) message = body.error.message;
      if (body.error?.code) code = body.error.code;
    } catch {
      /* ignore */
    }
    logger.warn("http_response_error", {
      method: "POST",
      path,
      status: response.status,
      code,
      durationMs,
    });
    throw new Error(`${code}: ${message}`);
  }
  return (await response.json()) as ApplicationOut;
}

export function submitClarificationFiles(
  id: string,
  items: { role: string; file: File }[],
): Promise<ApplicationOut> {
  const form = new FormData();
  for (const item of items) {
    form.append("role", item.role);
    form.append("file", item.file);
  }
  return multipartFetch(`/applications/${id}/clarification/files`, form);
}
