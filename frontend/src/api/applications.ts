import { apiFetch } from "./client";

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

export type ApplicationOut = {
  id: string;
  client_id: string;
  product_id: string;
  amount: string;
  term: number;
  status: string;
  car_condition?: "NEW" | "USED" | "ANY" | null;
  insurance_osago?: boolean | null;
  insurance_kasko?: boolean | null;
  grace_period?: boolean | null;
  property_amount?: string | null;
  down_payment?: string | null;
  property_kind?: "SECONDARY" | "NEWBUILD" | null;
};

export function createApplication(
  payload: ApplicationCreate,
): Promise<ApplicationOut> {
  return apiFetch<ApplicationOut>("/applications", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
