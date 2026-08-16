import { apiFetch } from "./client";

export type ApplicationCreate = {
  client_id: string;
  product_id: string;
  amount: string;
  term: number;
};

export type ApplicationOut = {
  id: string;
  client_id: string;
  product_id: string;
  amount: string;
  term: number;
  status: string;
};

export function createApplication(
  payload: ApplicationCreate,
): Promise<ApplicationOut> {
  return apiFetch<ApplicationOut>("/applications", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
