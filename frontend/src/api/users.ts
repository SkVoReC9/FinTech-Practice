import { apiFetch } from "./client";

export type UserOut = {
  id: string;
  email: string;
  full_name: string;
  age: number;
  income: string;
  obligations: string;
  balance: string;
  payment_balance: string;
  client_id: string;
};

export type UserRegister = {
  email: string;
  full_name: string;
  age: number;
  income: string;
  obligations: string;
};

export type UserLogin = {
  email: string;
  secret_code: string;
};

export type UserRecover = {
  email: string;
};

export type RegisterResponse = {
  user: UserOut;
  secret_code: string;
  client_id: string;
};

export type LoginResponse = {
  user: UserOut;
};

export type RecoverResponse = {
  user: UserOut;
  secret_code: string;
};

export function registerUser(payload: UserRegister): Promise<RegisterResponse> {
  return apiFetch<RegisterResponse>("/users/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function loginUser(payload: UserLogin): Promise<LoginResponse> {
  return apiFetch<LoginResponse>("/users/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function recoverUser(payload: UserRecover): Promise<RecoverResponse> {
  return apiFetch<RecoverResponse>("/users/recover", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getUser(id: string): Promise<UserOut> {
  return apiFetch<UserOut>(`/users/${id}`);
}

export function topUpPaymentBalance(
  userId: string,
  amount: string,
): Promise<UserOut> {
  return apiFetch<UserOut>(`/users/${userId}/payment-balance/top-up`, {
    method: "POST",
    body: JSON.stringify({ amount }),
  });
}
