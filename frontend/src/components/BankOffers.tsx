import { useMemo } from "react";
import type { Product } from "../api/products";
import {
  offerMatchesFilter,
  offersForProduct,
  type OfferFormFilter,
  type PartnerOffer,
} from "../lib/bankOffers";
import { formatMoney, formatRate } from "../lib/productDisplay";
import { getBank, type BankId } from "./bankMarks";
import { getMfo, type MfoId } from "./mfoMarks";

type Props = {
  product: Product;
  filter: OfferFormFilter;
  /** false on first visit — show all offers without turquoise highlight */
  filterActive: boolean;
};

function lenderMeta(offer: PartnerOffer) {
  if (offer.lenderKind === "mfo") {
    return getMfo(offer.lenderId as MfoId);
  }
  return getBank(offer.lenderId as BankId);
}

function termText(offer: PartnerOffer): string {
  const unit = offer.termUnit === "MONTH" ? "мес." : "дн.";
  if (offer.termFrom === offer.termTo) {
    return `${offer.termFrom} ${unit}`;
  }
  return `${offer.termFrom}–${offer.termTo} ${unit}`;
}

function rateText(offer: PartnerOffer): string {
  if (offer.rateFrom === offer.rateTo) {
    return `${formatRate(offer.rateFrom)}%`;
  }
  return `${formatRate(offer.rateFrom)}–${formatRate(offer.rateTo)}%`;
}

export function BankOffers({ product, filter, filterActive }: Props) {
  const offers = useMemo(
    () => offersForProduct(product.code, product.product_type),
    [product.code, product.product_type],
  );

  const matchIds = useMemo(() => {
    if (!filterActive) return new Set<string>();
    return new Set(
      offers.filter((o) => offerMatchesFilter(o, filter)).map((o) => o.id),
    );
  }, [offers, filter, filterActive]);

  if (offers.length === 0) return null;

  const isMfo = product.code === "MICRO_LOAN" || product.product_type === "LOAN";
  const matchCount = matchIds.size;

  return (
    <section className="bank-offers" aria-label="Предложения партнёров">
      <div className="bank-offers-head">
        <h3>{isMfo ? "Предложения МФО" : "Предложения банков"}</h3>
        <p>
          {filterActive
            ? `Подходит под параметры: ${matchCount} из ${offers.length} (выделены бирюзовым)`
            : "Все предложения. Измените параметры формы — подходящие подсветятся бирюзовым."}
        </p>
      </div>
      <ul className="bank-offers-list">
        {offers.map((offer) => {
          const lender = lenderMeta(offer);
          const fits = matchIds.has(offer.id);
          return (
            <li
              key={offer.id}
              className={`bank-offer-card${fits ? " bank-offer-card--fit" : ""}`}
            >
              <div className="bank-offer-top">
                <div className="bank-offer-lender">
                  <span className="bank-offer-mark">{lender.mark}</span>
                  <div>
                    <p className="bank-offer-bank">{lender.name}</p>
                    <h4 className="bank-offer-title">{offer.title}</h4>
                  </div>
                </div>
                <div className="bank-offer-side">
                  {offer.badge ? (
                    <span className="bank-offer-badge">{offer.badge}</span>
                  ) : null}
                  <p className="bank-offer-rate">от {rateText(offer)}</p>
                </div>
              </div>
              <p className="bank-offer-meta">
                {formatMoney(offer.amountFrom)} – {formatMoney(offer.amountTo)}
                {" · "}
                {termText(offer)}
              </p>
              {offer.note ? <p className="bank-offer-note">{offer.note}</p> : null}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
