import type { Product } from "../api/products";

function formatMoney(value: string): string {
  const n = Number(value);
  if (Number.isNaN(n)) return value;
  return new Intl.NumberFormat("ru-RU", {
    style: "currency",
    currency: "RUB",
    maximumFractionDigits: 0,
  }).format(n);
}

function termLabel(product: Product): string {
  const unit = product.term_unit === "MONTH" ? "мес." : "дн.";
  return `${product.min_term}–${product.max_term} ${unit}`;
}

function typeLabel(product: Product): string {
  return product.product_type === "CREDIT" ? "Кредит" : "Займ";
}

function displayName(product: Product): string {
  if (product.code === "CONSUMER_CREDIT") return "Потребительский кредит";
  if (product.code === "MICRO_LOAN") return "Микрозайм";
  return product.name;
}

type Props = {
  products: Product[];
  onApply: (product: Product) => void;
};

export function ProductOfferList({ products, onApply }: Props) {
  return (
    <section className="offer-list" aria-label="Продукты">
      {products.map((product) => (
        <article key={product.id} className="offer">
          <div>
            <span className="offer-type">{typeLabel(product)}</span>
            <h2 className="offer-title">{displayName(product)}</h2>
            <p className="offer-meta">
              {formatMoney(product.min_amount)} – {formatMoney(product.max_amount)}
              {" · "}
              {termLabel(product)}
              {" · "}
              ставка {product.min_annual_rate}%–{product.max_annual_rate}%
            </p>
          </div>
          <button type="button" className="btn" onClick={() => onApply(product)}>
            Оформить
          </button>
        </article>
      ))}
    </section>
  );
}
