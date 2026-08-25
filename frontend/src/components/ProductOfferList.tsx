import { Link } from "react-router-dom";
import type { Product } from "../api/products";
import {
  displayName,
  formatMoney,
  formatRate,
  productImage,
  termLabel,
  tileApproximatePayment,
} from "../lib/productDisplay";

type Props = {
  products: Product[];
};

function tileDescription(product: Product): string {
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

function tileBadge(product: Product): string | null {
  switch (product.code) {
    case "CONSUMER_CREDIT":
      return `от ${formatRate(product.min_annual_rate)}%`;
    case "MICRO_LOAN":
      return "До 60 дней";
    case "CREDIT_CARD":
      return "С грейсом";
    case "AUTOCREDIT":
      return `от ${formatRate(product.min_annual_rate)}%`;
    case "IPOTEKA":
      return `от ${formatRate(product.min_annual_rate)}%`;
    default:
      return null;
  }
}

export function ProductOfferList({ products }: Props) {
  return (
    <section className="tile-grid" aria-label="Продукты">
      {products.map((product) => {
        const badge = tileBadge(product);
        const payment = tileApproximatePayment(product);
        return (
          <Link
            key={product.id}
            to={`/products/${product.id}`}
            className="product-tile"
          >
            {badge ? <span className="product-tile-badge">{badge}</span> : null}
            <div className="product-tile-copy">
              <h2 className="product-tile-title">{displayName(product)}</h2>
              <p className="product-tile-desc">{tileDescription(product)}</p>
              {payment != null ? (
                <p className="product-tile-payment">
                  ≈ {formatMoney(payment)}/мес.
                </p>
              ) : null}
              <span className="product-tile-cta">Подобрать</span>
            </div>
            <img
              className="product-tile-art"
              src={productImage(product.code)}
              alt=""
              loading="lazy"
            />
          </Link>
        );
      })}
    </section>
  );
}
