import type { Product } from "../api/products";

const PRODUCT_IMAGES: Record<string, string> = {
  CONSUMER_CREDIT: "/products/credit.png",
  MICRO_LOAN: "/products/loan.png",
  CREDIT_CARD: "/products/card.png",
  AUTOCREDIT: "/products/autocredit.png",
  IPOTEKA: "/products/ipoteka.png",
};

export function productImage(code: string): string {
  return PRODUCT_IMAGES[code] ?? "/products/credit.png";
}

export function displayName(product: Product): string {
  switch (product.code) {
    case "CONSUMER_CREDIT":
      return "Потребительский кредит";
    case "MICRO_LOAN":
      return "Микрозайм";
    case "CREDIT_CARD":
      return "Кредитная карта";
    case "AUTOCREDIT":
      return "Автокредит";
    case "IPOTEKA":
      return "Ипотека";
    default:
      return product.name;
  }
}

export function tileDescription(product: Product): string {
  switch (product.code) {
    case "CONSUMER_CREDIT":
      return `${formatMoney(product.min_amount)} – ${formatMoney(product.max_amount)} · ${termLabel(product)}`;
    case "MICRO_LOAN":
      return `Быстрый займ на ${termLabel(product)}`;
    case "CREDIT_CARD":
      return `Лимит до ${formatMoney(product.max_amount)}`;
    case "AUTOCREDIT":
      return `На новый авто и с пробегом · ${termLabel(product)}`;
    case "IPOTEKA":
      return `Новостройка и вторичка · ${termLabel(product)}`;
    default:
      return `${formatMoney(product.min_amount)} – ${formatMoney(product.max_amount)}`;
  }
}

export function typeLabel(product: Product): string {
  switch (product.product_type) {
    case "CREDIT":
      return "Кредит";
    case "LOAN":
      return "Займ";
    case "CARD":
      return "Карта";
    case "IPOTEKA":
      return "Ипотека";
    case "AUTOCREDIT":
      return "Автокредит";
    default:
      return product.product_type;
  }
}

export function formatMoney(value: string | number): string {
  const n = typeof value === "number" ? value : Number(value);
  if (Number.isNaN(n)) return String(value);
  return new Intl.NumberFormat("ru-RU", {
    style: "currency",
    currency: "RUB",
    maximumFractionDigits: 2,
  }).format(n);
}

/** Rate percent with exactly 2 decimal places (e.g. 20.00). */
export function formatRate(value: string | number): string {
  const n = typeof value === "number" ? value : Number(value);
  if (Number.isNaN(n)) return String(value);
  return n.toFixed(2);
}

export function termLabel(product: Product): string {
  const unit = product.term_unit === "MONTH" ? "мес." : "дн.";
  if (product.min_term === product.max_term) {
    return `${product.min_term} ${unit}`;
  }
  return `${product.min_term}–${product.max_term} ${unit}`;
}

/** Annuity monthly payment; mid annual rate as percent. */
export function approximateMonthlyPayment(
  principal: number,
  annualRatePercent: number,
  months: number,
): number | null {
  if (!(principal > 0) || !(months > 0) || !(annualRatePercent >= 0)) {
    return null;
  }
  const r = annualRatePercent / 100 / 12;
  if (r === 0) {
    return roundMoney(principal / months);
  }
  const factor = (1 + r) ** months;
  const payment = (principal * r * factor) / (factor - 1);
  return roundMoney(payment);
}

export function midAnnualRate(product: Product): number {
  const min = Number(product.min_annual_rate);
  const max = Number(product.max_annual_rate);
  if (Number.isNaN(min) || Number.isNaN(max)) return 0;
  return (min + max) / 2;
}

function midAmount(product: Product): number {
  const min = Number(product.min_amount);
  const max = Number(product.max_amount);
  if (Number.isNaN(min) || Number.isNaN(max)) return 0;
  return roundMoney((min + max) / 2);
}

function midTermMonths(product: Product): number {
  if (product.term_unit !== "MONTH") return product.min_term;
  return Math.round((product.min_term + product.max_term) / 2);
}

/** Approximate monthly payment for catalog tiles (not for micro loans). */
export function tileApproximatePayment(product: Product): number | null {
  if (product.code === "MICRO_LOAN" || product.product_type === "LOAN") {
    return null;
  }
  if (product.term_unit !== "MONTH") {
    return null;
  }

  const amount = midAmount(product);
  const term = midTermMonths(product);
  const rate = midAnnualRate(product);
  return approximateMonthlyPayment(amount, rate, term);
}

function roundMoney(value: number): number {
  return Math.round((value + Number.EPSILON) * 100) / 100;
}
