import { apiFetch } from "./client";

export type ContractOut = {
  id: string;
  application_id: string;
  client_id: string;
  product_id: string;
  amount: string;
  term: number;
  term_unit: string;
  annual_rate: string;
  status: string;
  remaining_principal?: string;
  unpaid_interest?: string;
  last_payment_at?: string | null;
};

export type ScheduleItem = {
  id: string;
  contract_id: string;
  period_number: number;
  payment_amount: string;
  principal_amount: string;
  interest_amount: string;
  remaining_balance: string;
  paid_amount: string;
  status: string;
  due_date?: string | null;
  fine_amount?: string;
  penalty_amount?: string;
  remaining_due?: string;
  overdue?: boolean;
  overdue_since?: string | null;
};

export type PaymentOut = {
  id: string;
  contract_id: string;
  schedule_item_id: string;
  amount: string;
  contract_status: string;
  installment_status: string;
};

export type EarlyRepaymentQuote = {
  remaining_principal: string;
  unpaid_interest: string;
  max_amount: string;
  last_payment_at: string | null;
  as_of: string;
};

export type EarlyRepaymentOut = {
  payment: PaymentOut;
  remaining_principal: string;
  unpaid_interest: string;
  interest_paid: string;
  principal_paid: string;
};

export function getContractByApplication(
  applicationId: string,
): Promise<ContractOut> {
  return apiFetch<ContractOut>(`/applications/${applicationId}/contract`);
}

export function getSchedule(contractId: string): Promise<ScheduleItem[]> {
  return apiFetch<ScheduleItem[]>(`/contracts/${contractId}/schedule`);
}

export function processOverdue(
  contractId: string,
  asOf?: string,
): Promise<{ processed: number }> {
  const q = asOf ? `?as_of=${asOf}` : "";
  return apiFetch<{ processed: number }>(
    `/contracts/${contractId}/overdue/process${q}`,
    { method: "POST" },
  );
}

export function payFromBalance(
  contractId: string,
  payload: { amount: string; user_id: string },
): Promise<PaymentOut> {
  return apiFetch<PaymentOut>(`/contracts/${contractId}/payments/from-balance`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getEarlyRepaymentQuote(
  contractId: string,
  asOf?: string,
): Promise<EarlyRepaymentQuote> {
  const q = asOf ? `?as_of=${asOf}` : "";
  return apiFetch<EarlyRepaymentQuote>(
    `/contracts/${contractId}/early-repayment/quote${q}`,
  );
}

export function earlyRepayFromBalance(
  contractId: string,
  payload: { amount: string; user_id: string; as_of?: string },
): Promise<EarlyRepaymentOut> {
  return apiFetch<EarlyRepaymentOut>(`/contracts/${contractId}/early-repayment`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
