import { apiFetch } from "./client";

export type ClientCreate = {
  full_name: string;
  age: number;
  income: string;
  current_load: string;
  credit_rating: number;
};

export type ClientOut = ClientCreate & { id: string };

export function createClient(payload: ClientCreate): Promise<ClientOut> {
  return apiFetch<ClientOut>("/clients", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
