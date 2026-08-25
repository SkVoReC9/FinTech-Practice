import { apiFetch } from "./client";

export type Product = {
  id: string;
  code: string;
  name: string;
  product_type: "CREDIT" | "LOAN" | "CARD" | "IPOTEKA" | "AUTOCREDIT";
  min_amount: string;
  max_amount: string;
  min_term: number;
  max_term: number;
  term_unit: "MONTH" | "DAY";
  min_annual_rate: string;
  max_annual_rate: string;
};

export function listProducts(): Promise<Product[]> {
  return apiFetch<Product[]>("/products");
}
