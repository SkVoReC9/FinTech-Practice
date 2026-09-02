import { useEffect, useMemo, useState } from "react";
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
  /** Actual form values used for apply eligibility (always checked). */
  applyAmount: number | null;
  applyTerm: number | null;
  applyReady: boolean;
  submitting: boolean;
  onApplyOffer: (offer: PartnerOffer, lenderName: string) => void;
  onFocusOffer?: (offer: PartnerOffer | null) => void;
  /** Amount/term chosen inside expanded offer card. */
  onOfferParamsChange?: (amount: number, term: number) => void;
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

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

function OfferParamsForm({
  offer,
  initialAmount,
  initialTerm,
  onChange,
}: {
  offer: PartnerOffer;
  initialAmount: number | null;
  initialTerm: number | null;
  onChange: (amount: number, term: number) => void;
}) {
  const unit = offer.termUnit === "DAY" ? "дн." : "мес.";
  const startAmount = clamp(
    initialAmount != null && initialAmount > 0
      ? initialAmount
      : offer.amountFrom,
    offer.amountFrom,
    offer.amountTo,
  );
  const startTerm = clamp(
    initialTerm != null && initialTerm > 0 ? initialTerm : offer.termFrom,
    offer.termFrom,
    offer.termTo,
  );
  const [amount, setAmount] = useState(String(startAmount));
  const [term, setTerm] = useState(String(startTerm));

  useEffect(() => {
    const a = clamp(
      initialAmount != null && initialAmount > 0
        ? initialAmount
        : offer.amountFrom,
      offer.amountFrom,
      offer.amountTo,
    );
    const t = clamp(
      initialTerm != null && initialTerm > 0 ? initialTerm : offer.termFrom,
      offer.termFrom,
      offer.termTo,
    );
    setAmount(a.toFixed(2));
    setTerm(String(t));
    onChange(a, t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [offer.id]);

  function emitAmount(raw: string) {
    setAmount(raw);
    const n = Number(raw);
    const t = Number(term);
    if (!Number.isFinite(n) || !Number.isFinite(t)) return;
    onChange(clamp(n, offer.amountFrom, offer.amountTo), clamp(t, offer.termFrom, offer.termTo));
  }

  function emitTerm(raw: string) {
    setTerm(raw);
    const n = Number(amount);
    const t = Number(raw);
    if (!Number.isFinite(n) || !Number.isFinite(t)) return;
    onChange(clamp(n, offer.amountFrom, offer.amountTo), clamp(t, offer.termFrom, offer.termTo));
  }

  return (
    <div className="bank-offer-params form-grid">
      <div className="form-field">
        <label htmlFor={`offer_amount_${offer.id}`}>Сумма</label>
        <input
          id={`offer_amount_${offer.id}`}
          type="number"
          min={offer.amountFrom}
          max={offer.amountTo}
          step="0.01"
          value={amount}
          onChange={(e) => emitAmount(e.target.value)}
        />
        <span className="field-hint">
          {formatMoney(offer.amountFrom)} – {formatMoney(offer.amountTo)}
        </span>
      </div>
      <div className="form-field">
        <label htmlFor={`offer_term_${offer.id}`}>Срок ({unit})</label>
        <input
          id={`offer_term_${offer.id}`}
          type="number"
          min={offer.termFrom}
          max={offer.termTo}
          value={term}
          onChange={(e) => emitTerm(e.target.value)}
        />
        <span className="field-hint">
          {offer.termFrom}–{offer.termTo} {unit}
        </span>
      </div>
    </div>
  );
}

export function BankOffers({
  product,
  filter,
  filterActive,
  applyAmount,
  applyTerm,
  applyReady,
  submitting,
  onApplyOffer,
  onFocusOffer,
  onOfferParamsChange,
}: Props) {
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const offers = useMemo(
    () => offersForProduct(product.code, product.product_type),
    [product.code, product.product_type],
  );

  const applyFilter: OfferFormFilter = {
    amount: applyAmount,
    term: applyTerm,
    carCondition: filter.carCondition,
    gracePeriod: filter.gracePeriod,
    housingType: filter.housingType,
  };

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
            ? `Подходит под параметры: ${matchCount} из ${offers.length} (выделены бирюзовым). В карточке оффера можно точечно задать сумму и срок.`
            : "Раскройте предложение и задайте сумму/срок в его лимитах. Параметры также синхронизируются с формой выше."}
        </p>
      </div>
      <ul className="bank-offers-list">
        {offers.map((offer) => {
          const lender = lenderMeta(offer);
          const fits = matchIds.has(offer.id);
          const expanded = expandedId === offer.id;
          const paramsOk =
            !filterActive || offerMatchesFilter(offer, applyFilter);
          const canApply = applyReady && paramsOk && !submitting;

          return (
            <li
              key={offer.id}
              className={`bank-offer-card${fits ? " bank-offer-card--fit" : ""}${
                expanded ? " bank-offer-card--expanded" : ""
              }`}
            >
              <button
                type="button"
                className="bank-offer-toggle"
                aria-expanded={expanded}
                onClick={() => {
                  setExpandedId((prev) => {
                    const next = prev === offer.id ? null : offer.id;
                    onFocusOffer?.(next ? offer : null);
                    return next;
                  });
                }}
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
                    <span className="bank-offer-chevron" aria-hidden>
                      {expanded ? "▴" : "▾"}
                    </span>
                  </div>
                </div>
                <p className="bank-offer-meta">
                  {formatMoney(offer.amountFrom)} – {formatMoney(offer.amountTo)}
                  {" · "}
                  {termText(offer)}
                </p>
                {offer.note ? <p className="bank-offer-note">{offer.note}</p> : null}
              </button>

              {expanded ? (
                <div className="bank-offer-expand">
                  <OfferParamsForm
                    offer={offer}
                    initialAmount={applyAmount}
                    initialTerm={applyTerm}
                    onChange={(amount, term) => {
                      onOfferParamsChange?.(amount, term);
                    }}
                  />
                  <dl className="bank-offer-details">
                    <div>
                      <dt>Ставка</dt>
                      <dd>от {rateText(offer)}</dd>
                    </div>
                    {offer.note ? (
                      <div className="full">
                        <dt>Описание</dt>
                        <dd>{offer.note}</dd>
                      </div>
                    ) : null}
                  </dl>
                  {!paramsOk && filterActive ? (
                    <p className="bank-offer-hint">
                      Сумма или срок вне лимитов этого предложения. Поправьте
                      поля выше в карточке.
                    </p>
                  ) : null}
                  {!applyReady ? (
                    <p className="bank-offer-hint">
                      Заполните дополнительные параметры продукта в форме выше
                      (если есть), затем оформите заявку.
                    </p>
                  ) : null}
                  <button
                    type="button"
                    className="btn"
                    disabled={!canApply}
                    onClick={() => onApplyOffer(offer, lender.name)}
                  >
                    {submitting ? "Отправка…" : "Оформить заявку по предложению"}
                  </button>
                </div>
              ) : null}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
