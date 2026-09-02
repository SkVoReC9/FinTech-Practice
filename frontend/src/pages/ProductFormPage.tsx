import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  createApplication,
  submitApplication as submitApplicationApi,
  type ApplicationCreate,
  type OfferSnapshot,
} from "../api/applications";
import { listProducts, type Product } from "../api/products";
import { ApplicationAccepted } from "../components/ApplicationAccepted";
import { AuthModal } from "../components/AuthModal";
import { catalogHomePath, catalogPath, tabForProduct } from "../components/AppHeader";
import { BankOffers } from "../components/BankOffers";
import { ChoiceButtons, ToggleButtons } from "../components/ChoiceButtons";
import type { OfferFormFilter, PartnerOffer } from "../lib/bankOffers";
import {
  approximateMonthlyPayment,
  displayName,
  formatMoney,
  midAnnualRate,
  tileDescription,
} from "../lib/productDisplay";
import { getSession, type Session } from "../lib/session";
import { logger } from "../lib/logger";

export type ProductApplyValues = {
  amount: string;
  term: number;
  car_condition?: "NEW" | "USED" | "ANY";
  insurance_osago?: boolean;
  insurance_kasko?: boolean;
  grace_period?: boolean;
  property_amount?: string;
  down_payment?: string;
  property_kind?: "SECONDARY" | "NEWBUILD";
  ready: boolean;
};

function isAutocredit(product: Product): boolean {
  return product.code === "AUTOCREDIT" || product.product_type === "AUTOCREDIT";
}

function parseAmount(raw: string): number | null {
  const n = Number(raw);
  return Number.isFinite(n) && raw.trim() !== "" ? n : null;
}

function parseTerm(raw: string): number | null {
  const n = Number(raw);
  return Number.isFinite(n) && raw.trim() !== "" ? n : null;
}

function toMoneyString(raw: string | number): string {
  const n = typeof raw === "number" ? raw : Number(raw);
  if (!Number.isFinite(n)) return String(raw).trim();
  return n.toFixed(2);
}

function toRateString(value: number): string {
  return value.toFixed(4);
}

function buildOfferSnapshot(
  product: Product,
  offer: PartnerOffer,
  lenderName: string,
): OfferSnapshot {
  return {
    offer_id: offer.id,
    title: offer.title,
    lender_kind: offer.lenderKind,
    lender_id: offer.lenderId,
    lender_name: lenderName,
    rate_from: toRateString(offer.rateFrom),
    rate_to: toRateString(offer.rateTo),
    amount_from: toMoneyString(offer.amountFrom),
    amount_to: toMoneyString(offer.amountTo),
    term_from: offer.termFrom,
    term_to: offer.termTo,
    term_unit: offer.termUnit,
    note: offer.note ?? null,
    badge: offer.badge ?? null,
    product_code: product.code,
    product_type: product.product_type,
    product_name: displayName(product),
    product_description: tileDescription(product),
    product_min_amount: toMoneyString(product.min_amount),
    product_max_amount: toMoneyString(product.max_amount),
    product_min_term: product.min_term,
    product_max_term: product.max_term,
    product_term_unit: product.term_unit === "DAY" ? "DAY" : "MONTH",
    product_min_annual_rate: product.min_annual_rate,
    product_max_annual_rate: product.max_annual_rate,
  };
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

export type FormLimits = {
  minAmount: number;
  maxAmount: number;
  minTerm: number;
  maxTerm: number;
  boundOfferId: string | null;
  boundLabel: string | null;
  preferredAmount: string | null;
  preferredTerm: number | null;
};

function limitsFromProduct(product: Product): FormLimits {
  return {
    minAmount: Number(product.min_amount),
    maxAmount: Number(product.max_amount),
    minTerm: product.min_term,
    maxTerm: product.max_term,
    boundOfferId: null,
    boundLabel: null,
    preferredAmount: null,
    preferredTerm: null,
  };
}

function limitsFromOffer(product: Product, offer: PartnerOffer): FormLimits {
  const minAmount = Math.max(Number(product.min_amount), offer.amountFrom);
  const maxAmount = Math.min(Number(product.max_amount), offer.amountTo);
  const minTerm = Math.max(product.min_term, offer.termFrom);
  const maxTerm = Math.min(product.max_term, offer.termTo);
  return {
    minAmount,
    maxAmount: Math.max(minAmount, maxAmount),
    minTerm,
    maxTerm: Math.max(minTerm, maxTerm),
    boundOfferId: offer.id,
    boundLabel: offer.title,
    preferredAmount: null,
    preferredTerm: null,
  };
}

/** If user never edited the form, fit amount/term into the chosen offer. */
function valuesForOffer(
  values: ProductApplyValues,
  offer: PartnerOffer,
  paramsTouched: boolean,
): ProductApplyValues {
  if (paramsTouched) return values;
  const raw = parseAmount(values.amount);
  const baseAmount = raw != null && raw > 0 ? raw : offer.amountFrom;
  const amount = clamp(baseAmount, offer.amountFrom, offer.amountTo);
  const term = clamp(values.term, offer.termFrom, offer.termTo);
  return {
    ...values,
    amount: toMoneyString(amount),
    term,
  };
}

export function ProductFormPage() {
  const { productId } = useParams<{ productId: string }>();
  const navigate = useNavigate();
  const [product, setProduct] = useState<Product | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [offerFilter, setOfferFilter] = useState<OfferFormFilter>({
    amount: null,
    term: null,
  });
  const [filterActive, setFilterActive] = useState(false);
  const [applyValues, setApplyValues] = useState<ProductApplyValues | null>(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [acceptedId, setAcceptedId] = useState<string | null>(null);
  const [pendingOffer, setPendingOffer] = useState<{
    offer: PartnerOffer;
    lenderName: string;
  } | null>(null);
  const [focusedOffer, setFocusedOffer] = useState<PartnerOffer | null>(null);
  const [offerDraft, setOfferDraft] = useState<{
    amount: string;
    term: number;
  } | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      setLoadError(null);
      setNotFound(false);
      setFilterActive(false);
      setOfferFilter({ amount: null, term: null });
      setApplyValues(null);
      setAuthOpen(false);
      setSubmitError(null);
      setAcceptedId(null);
      setPendingOffer(null);
      setFocusedOffer(null);
      setOfferDraft(null);
      try {
        const items = await listProducts();
        if (cancelled) return;
        const found = items.find((p) => p.id === productId) ?? null;
        if (!found) {
          setNotFound(true);
          setProduct(null);
        } else {
          setProduct(found);
        }
      } catch (err) {
        if (!cancelled) {
          setLoadError(
            err instanceof Error ? err.message : "Не удалось загрузить продукт",
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [productId]);

  const catalogBack = product
    ? catalogPath(tabForProduct(product))
    : catalogHomePath();

  const formLimits = useMemo(() => {
    if (!product) return null;
    const base = focusedOffer
      ? limitsFromOffer(product, focusedOffer)
      : limitsFromProduct(product);
    if (!offerDraft) return base;
    return {
      ...base,
      preferredAmount: offerDraft.amount,
      preferredTerm: offerDraft.term,
    };
  }, [product, focusedOffer, offerDraft]);

  const handleFilterChange = (filter: OfferFormFilter, fromUser: boolean) => {
    setOfferFilter(filter);
    if (fromUser) setFilterActive(true);
  };

  function handleOfferParamsChange(amount: number, term: number) {
    const amountStr = toMoneyString(amount);
    setOfferDraft({ amount: amountStr, term });
    setFilterActive(true);
    setOfferFilter((prev) => ({
      ...prev,
      amount,
      term,
    }));
    setApplyValues((prev) =>
      prev ? { ...prev, amount: amountStr, term } : prev,
    );
  }

  function handleFocusOffer(offer: PartnerOffer | null) {
    setFocusedOffer(offer);
    if (!offer) setOfferDraft(null);
  }

  async function submitApplication(
    session: Session,
    values: ProductApplyValues,
    offer: PartnerOffer,
    lenderName: string,
  ) {
    if (!product) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      const payload: ApplicationCreate = {
        client_id: session.clientId,
        product_id: product.id,
        amount: toMoneyString(values.amount),
        term: values.term,
        offer_snapshot: buildOfferSnapshot(product, offer, lenderName),
      };
      if (values.car_condition != null) payload.car_condition = values.car_condition;
      if (values.insurance_osago != null) payload.insurance_osago = values.insurance_osago;
      if (values.insurance_kasko != null) payload.insurance_kasko = values.insurance_kasko;
      if (values.grace_period != null) payload.grace_period = values.grace_period;
      if (values.property_amount != null) {
        payload.property_amount = toMoneyString(values.property_amount);
      }
      if (values.down_payment != null && values.down_payment.trim() !== "") {
        payload.down_payment = toMoneyString(values.down_payment);
      }
      if (values.property_kind != null) payload.property_kind = values.property_kind;

      const app = await createApplication(payload);
      const submitted = await submitApplicationApi(app.id);
      logger.info("ui_application_created", {
        applicationId: submitted.id,
        productId: product.id,
        offerId: offer.id,
        clientId: session.clientId,
        status: submitted.status,
      });
      setAcceptedId(submitted.id);
      setPendingOffer(null);
    } catch (err) {
      setSubmitError(
        err instanceof Error ? err.message : "Не удалось создать заявку",
      );
    } finally {
      setSubmitting(false);
    }
  }

  function handleApplyOffer(offer: PartnerOffer, lenderName: string) {
    if (!applyValues?.ready) {
      setSubmitError("Заполните параметры продукта перед оформлением.");
      return;
    }
    const fitted = valuesForOffer(applyValues, offer, filterActive);
    if (filterActive) {
      const amount = parseAmount(fitted.amount);
      if (
        amount == null ||
        amount < offer.amountFrom ||
        amount > offer.amountTo ||
        fitted.term < offer.termFrom ||
        fitted.term > offer.termTo
      ) {
        setSubmitError(
          `Сумма/срок заявки вне лимитов предложения (${formatMoney(offer.amountFrom)}–${formatMoney(offer.amountTo)}, ${offer.termFrom}–${offer.termTo} ${offer.termUnit === "DAY" ? "дн." : "мес."}).`,
        );
        return;
      }
    }
    setSubmitError(null);
    setPendingOffer({ offer, lenderName });
    const session = getSession();
    if (session) {
      void submitApplication(session, fitted, offer, lenderName);
      return;
    }
    setAuthOpen(true);
  }

  function handleAuthenticated(session: Session) {
    setAuthOpen(false);
    if (!applyValues?.ready || !pendingOffer) {
      setSubmitError("Выберите предложение банка и заполните параметры.");
      return;
    }
    const fitted = valuesForOffer(
      applyValues,
      pendingOffer.offer,
      filterActive,
    );
    void submitApplication(
      session,
      fitted,
      pendingOffer.offer,
      pendingOffer.lenderName,
    );
  }

  if (loading) {
    return <p className="status-line">Загрузка продукта…</p>;
  }

  if (loadError) {
    return (
      <section className="panel">
        <div className="error-box">{loadError}</div>
        <p className="form-back">
          <Link to={catalogBack}>← К каталогу</Link>
        </p>
      </section>
    );
  }

  if (notFound || !product) {
    return (
      <section className="panel">
        <h2>Продукт не найден</h2>
        <p className="panel-lead">Проверьте ссылку или вернитесь в каталог.</p>
        <p className="form-back">
          <Link to={catalogHomePath()}>← К каталогу</Link>
        </p>
      </section>
    );
  }

  if (acceptedId) {
    return (
      <ApplicationAccepted
        applicationId={acceptedId}
        onBack={() => navigate(catalogBack)}
      />
    );
  }

  return (
    <>
      <section className="panel product-form-page" aria-label="Параметры продукта">
        <p className="form-back">
          <Link to={catalogBack}>← К каталогу</Link>
        </p>
        <h2>{displayName(product)}</h2>
        <p className="panel-lead">
          Нажмите на предложение банка ниже — поля суммы и срока ограничатся
          лимитами этого оффера. Если вы ещё не вошли, откроется форма входа или
          регистрации.
          {focusedOffer ? (
            <>
              {" "}
              Сейчас выбрано: <strong>{focusedOffer.title}</strong>.
            </>
          ) : null}
        </p>
        {formLimits ? (
          <ProductSpecificForm
            product={product}
            limits={formLimits}
            onFilterChange={handleFilterChange}
            onApplyValuesChange={setApplyValues}
          />
        ) : null}
        {submitError ? <div className="error-box">{submitError}</div> : null}
      </section>
      <BankOffers
        product={product}
        filter={offerFilter}
        filterActive={filterActive}
        applyAmount={
          applyValues?.amount != null ? parseAmount(applyValues.amount) : null
        }
        applyTerm={applyValues?.term ?? null}
        applyReady={Boolean(applyValues?.ready)}
        submitting={submitting}
        onApplyOffer={handleApplyOffer}
        onFocusOffer={handleFocusOffer}
        onOfferParamsChange={handleOfferParamsChange}
      />
      <AuthModal
        open={authOpen}
        onClose={() => {
          if (!submitting) {
            setAuthOpen(false);
            setPendingOffer(null);
          }
        }}
        onAuthenticated={handleAuthenticated}
      />
    </>
  );
}

type FormProps = {
  product: Product;
  limits: FormLimits;
  onFilterChange: (filter: OfferFormFilter, fromUser: boolean) => void;
  onApplyValuesChange: (values: ProductApplyValues) => void;
};

function ProductSpecificForm({
  product,
  limits,
  onFilterChange,
  onApplyValuesChange,
}: FormProps) {
  const shared = { product, limits, onFilterChange, onApplyValuesChange };
  if (isAutocredit(product)) {
    return <AutocreditForm {...shared} />;
  }
  switch (product.code) {
    case "CONSUMER_CREDIT":
      return <ConsumerCreditForm {...shared} />;
    case "MICRO_LOAN":
      return <MicroLoanForm {...shared} />;
    case "CREDIT_CARD":
      return <CreditCardForm {...shared} />;
    case "IPOTEKA":
      return <IpotekaForm {...shared} />;
    default:
      switch (product.product_type) {
        case "CREDIT":
          return <ConsumerCreditForm {...shared} />;
        case "LOAN":
          return <MicroLoanForm {...shared} />;
        case "CARD":
          return <CreditCardForm {...shared} />;
        case "IPOTEKA":
          return <IpotekaForm {...shared} />;
        default:
          return (
            <p className="status-line">Форма для этого продукта пока не настроена.</p>
          );
      }
  }
}

function amountHint(limits: FormLimits): string {
  const range = `${formatMoney(limits.minAmount)} – ${formatMoney(limits.maxAmount)}`;
  return limits.boundLabel ? `${range} · лимиты предложения` : range;
}

function termHint(limits: FormLimits, unit: string): string {
  const range = `${limits.minTerm}–${limits.maxTerm} ${unit}`;
  return limits.boundLabel ? `${range} · лимиты предложения` : range;
}

function amountInRange(raw: string, limits: FormLimits): boolean {
  const n = parseAmount(raw);
  if (n == null) return false;
  return n >= limits.minAmount && n <= limits.maxAmount;
}

function termInRange(raw: string, limits: FormLimits): boolean {
  const n = parseTerm(raw);
  if (n == null) return false;
  return n >= limits.minTerm && n <= limits.maxTerm;
}

function ConsumerCreditForm({
  product,
  limits,
  onFilterChange,
  onApplyValuesChange,
}: FormProps) {
  const [amount, setAmount] = useState(String(limits.minAmount));
  const [term, setTerm] = useState(String(limits.minTerm));

  const emit = (nextAmount: string, nextTerm: string, fromUser: boolean) => {
    onFilterChange(
      { amount: parseAmount(nextAmount), term: parseTerm(nextTerm) },
      fromUser,
    );
  };

  useEffect(() => {
    emit(amount, term, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [product.id]);

  useEffect(() => {
    if (!limits.boundOfferId) return;
    const rawA = parseAmount(amount);
    const rawT = parseTerm(term);
    const nextA = clamp(
      rawA != null && rawA > 0 ? rawA : limits.minAmount,
      limits.minAmount,
      limits.maxAmount,
    );
    const nextT = clamp(rawT ?? limits.minTerm, limits.minTerm, limits.maxTerm);
    const aStr = toMoneyString(nextA);
    const tStr = String(nextT);
    setAmount(aStr);
    setTerm(tStr);
    emit(aStr, tStr, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [limits.boundOfferId, limits.minAmount, limits.maxAmount, limits.minTerm, limits.maxTerm]);

  useEffect(() => {
    if (limits.preferredAmount == null && limits.preferredTerm == null) return;
    const aStr = limits.preferredAmount ?? amount;
    const tStr =
      limits.preferredTerm != null ? String(limits.preferredTerm) : term;
    setAmount(aStr);
    setTerm(tStr);
    emit(aStr, tStr, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [limits.preferredAmount, limits.preferredTerm]);

  useEffect(() => {
    const termNum = parseTerm(term);
    onApplyValuesChange({
      amount,
      term: termNum ?? limits.minTerm,
      ready: amountInRange(amount, limits) && termInRange(term, limits),
    });
  }, [amount, term, limits, onApplyValuesChange]);

  const payment = useMemo(() => {
    const p = Number(amount);
    const n = Number(term);
    const rate = midAnnualRate(product);
    return approximateMonthlyPayment(p, rate, n);
  }, [amount, term, product]);

  return (
    <form className="product-form" onSubmit={(e) => e.preventDefault()}>
      <div className="form-grid">
        <div className="form-field">
          <label htmlFor="credit_amount">Сумма кредита</label>
          <input
            id="credit_amount"
            type="number"
            min={limits.minAmount}
            max={limits.maxAmount}
            step="0.01"
            value={amount}
            onChange={(e) => {
              const next = e.target.value;
              setAmount(next);
              emit(next, term, true);
            }}
          />
          <span className="field-hint">{amountHint(limits)}</span>
        </div>
        <div className="form-field">
          <label htmlFor="credit_term">Срок (мес.)</label>
          <input
            id="credit_term"
            type="number"
            min={limits.minTerm}
            max={limits.maxTerm}
            value={term}
            onChange={(e) => {
              const next = e.target.value;
              setTerm(next);
              emit(amount, next, true);
            }}
          />
          <span className="field-hint">{termHint(limits, "мес.")}</span>
        </div>
      </div>
      {payment != null ? (
        <p className="payment-estimate">
          Приблизительный платёж: {formatMoney(payment)}/мес.
        </p>
      ) : null}
    </form>
  );
}

function MicroLoanForm({
  product,
  limits,
  onFilterChange,
  onApplyValuesChange,
}: FormProps) {
  const [amount, setAmount] = useState(String(limits.minAmount));
  const [term, setTerm] = useState(String(limits.minTerm));

  const emit = (nextAmount: string, nextTerm: string, fromUser: boolean) => {
    onFilterChange(
      { amount: parseAmount(nextAmount), term: parseTerm(nextTerm) },
      fromUser,
    );
  };

  useEffect(() => {
    emit(amount, term, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [product.id]);

  useEffect(() => {
    if (!limits.boundOfferId) return;
    const rawA = parseAmount(amount);
    const rawT = parseTerm(term);
    const nextA = clamp(
      rawA != null && rawA > 0 ? rawA : limits.minAmount,
      limits.minAmount,
      limits.maxAmount,
    );
    const nextT = clamp(rawT ?? limits.minTerm, limits.minTerm, limits.maxTerm);
    const aStr = toMoneyString(nextA);
    const tStr = String(nextT);
    setAmount(aStr);
    setTerm(tStr);
    emit(aStr, tStr, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [limits.boundOfferId, limits.minAmount, limits.maxAmount, limits.minTerm, limits.maxTerm]);

  useEffect(() => {
    if (limits.preferredAmount == null && limits.preferredTerm == null) return;
    const aStr = limits.preferredAmount ?? amount;
    const tStr =
      limits.preferredTerm != null ? String(limits.preferredTerm) : term;
    setAmount(aStr);
    setTerm(tStr);
    emit(aStr, tStr, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [limits.preferredAmount, limits.preferredTerm]);

  useEffect(() => {
    const termNum = parseTerm(term);
    onApplyValuesChange({
      amount,
      term: termNum ?? limits.minTerm,
      ready: amountInRange(amount, limits) && termInRange(term, limits),
    });
  }, [amount, term, limits, onApplyValuesChange]);

  return (
    <form className="product-form" onSubmit={(e) => e.preventDefault()}>
      <div className="form-grid">
        <div className="form-field">
          <label htmlFor="loan_amount">Сумма займа</label>
          <input
            id="loan_amount"
            type="number"
            min={limits.minAmount}
            max={limits.maxAmount}
            step="0.01"
            value={amount}
            onChange={(e) => {
              const next = e.target.value;
              setAmount(next);
              emit(next, term, true);
            }}
          />
          <span className="field-hint">{amountHint(limits)}</span>
        </div>
        <div className="form-field">
          <label htmlFor="loan_term">Срок (дн.)</label>
          <input
            id="loan_term"
            type="number"
            min={limits.minTerm}
            max={limits.maxTerm}
            value={term}
            onChange={(e) => {
              const next = e.target.value;
              setTerm(next);
              emit(amount, next, true);
            }}
          />
          <span className="field-hint">{termHint(limits, "дн.")}</span>
        </div>
      </div>
    </form>
  );
}

function AutocreditForm({
  product,
  limits,
  onFilterChange,
  onApplyValuesChange,
}: FormProps) {
  const [amount, setAmount] = useState(String(limits.minAmount));
  const [term, setTerm] = useState(String(limits.minTerm));
  const [carCondition, setCarCondition] = useState<"NEW" | "USED" | "ANY">("ANY");
  const [insuranceOsago, setInsuranceOsago] = useState(false);
  const [insuranceKasko, setInsuranceKasko] = useState(false);

  const emit = (
    nextAmount: string,
    nextTerm: string,
    nextCar: "NEW" | "USED" | "ANY",
    fromUser: boolean,
  ) => {
    onFilterChange(
      {
        amount: parseAmount(nextAmount),
        term: parseTerm(nextTerm),
        carCondition: nextCar,
      },
      fromUser,
    );
  };

  useEffect(() => {
    emit(amount, term, carCondition, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [product.id]);

  useEffect(() => {
    if (!limits.boundOfferId) return;
    const rawA = parseAmount(amount);
    const rawT = parseTerm(term);
    const nextA = clamp(
      rawA != null && rawA > 0 ? rawA : limits.minAmount,
      limits.minAmount,
      limits.maxAmount,
    );
    const nextT = clamp(rawT ?? limits.minTerm, limits.minTerm, limits.maxTerm);
    const aStr = toMoneyString(nextA);
    const tStr = String(nextT);
    setAmount(aStr);
    setTerm(tStr);
    emit(aStr, tStr, carCondition, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [limits.boundOfferId, limits.minAmount, limits.maxAmount, limits.minTerm, limits.maxTerm]);

  useEffect(() => {
    if (limits.preferredAmount == null && limits.preferredTerm == null) return;
    const aStr = limits.preferredAmount ?? amount;
    const tStr =
      limits.preferredTerm != null ? String(limits.preferredTerm) : term;
    setAmount(aStr);
    setTerm(tStr);
    emit(aStr, tStr, carCondition, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [limits.preferredAmount, limits.preferredTerm]);

  useEffect(() => {
    const termNum = parseTerm(term);
    const insuranceOk = insuranceOsago || insuranceKasko;
    onApplyValuesChange({
      amount,
      term: termNum ?? limits.minTerm,
      car_condition: carCondition,
      insurance_osago: insuranceOsago,
      insurance_kasko: insuranceKasko,
      ready:
        amountInRange(amount, limits) &&
        termInRange(term, limits) &&
        insuranceOk,
    });
  }, [
    amount,
    term,
    carCondition,
    insuranceOsago,
    insuranceKasko,
    limits,
    onApplyValuesChange,
  ]);

  return (
    <form className="product-form" onSubmit={(e) => e.preventDefault()}>
      <div className="form-grid">
        <div className="form-field">
          <label htmlFor="auto_amount">Сумма кредита</label>
          <input
            id="auto_amount"
            type="number"
            min={limits.minAmount}
            max={limits.maxAmount}
            step="0.01"
            value={amount}
            onChange={(e) => {
              const next = e.target.value;
              setAmount(next);
              emit(next, term, carCondition, true);
            }}
          />
          <span className="field-hint">{amountHint(limits)}</span>
        </div>
        <div className="form-field">
          <label htmlFor="auto_term">Срок (мес.)</label>
          <input
            id="auto_term"
            type="number"
            min={limits.minTerm}
            max={limits.maxTerm}
            value={term}
            onChange={(e) => {
              const next = e.target.value;
              setTerm(next);
              emit(amount, next, carCondition, true);
            }}
          />
          <span className="field-hint">{termHint(limits, "мес.")}</span>
        </div>
        <fieldset className="form-field full choice-group">
          <legend>Авто</legend>
          <ChoiceButtons
            ariaLabel="Тип авто"
            value={carCondition}
            onChange={(value) => {
              setCarCondition(value);
              emit(amount, term, value, true);
            }}
            options={[
              { value: "NEW", label: "Новый" },
              { value: "USED", label: "С пробегом" },
              { value: "ANY", label: "Любой" },
            ]}
          />
        </fieldset>
        <fieldset className="form-field full choice-group">
          <legend>Страхование</legend>
          <ToggleButtons
            ariaLabel="Страхование"
            values={{ osago: insuranceOsago, kasko: insuranceKasko }}
            onToggle={(key) => {
              if (key === "osago") setInsuranceOsago((v) => !v);
              if (key === "kasko") setInsuranceKasko((v) => !v);
            }}
            options={[
              { key: "osago", label: "ОСАГО" },
              { key: "kasko", label: "КАСКО" },
            ]}
          />
        </fieldset>
      </div>
    </form>
  );
}

function CreditCardForm({
  product,
  limits,
  onFilterChange,
  onApplyValuesChange,
}: FormProps) {
  const [limit, setLimit] = useState(String(limits.minAmount));
  const [gracePeriod, setGracePeriod] = useState(true);

  const emit = (nextLimit: string, nextGrace: boolean, fromUser: boolean) => {
    onFilterChange(
      {
        amount: parseAmount(nextLimit),
        term: product.min_term,
        gracePeriod: nextGrace,
      },
      fromUser,
    );
  };

  useEffect(() => {
    emit(limit, gracePeriod, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [product.id]);

  useEffect(() => {
    if (!limits.boundOfferId) return;
    const rawA = parseAmount(limit);
    const nextA = clamp(
      rawA != null && rawA > 0 ? rawA : limits.minAmount,
      limits.minAmount,
      limits.maxAmount,
    );
    const aStr = toMoneyString(nextA);
    setLimit(aStr);
    emit(aStr, gracePeriod, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [limits.boundOfferId, limits.minAmount, limits.maxAmount]);

  useEffect(() => {
    if (limits.preferredAmount == null) return;
    setLimit(limits.preferredAmount);
    emit(limits.preferredAmount, gracePeriod, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [limits.preferredAmount]);

  useEffect(() => {
    onApplyValuesChange({
      amount: limit,
      term: product.min_term,
      grace_period: gracePeriod,
      ready: amountInRange(limit, limits),
    });
  }, [limit, gracePeriod, product.min_term, limits, onApplyValuesChange]);

  return (
    <form className="product-form" onSubmit={(e) => e.preventDefault()}>
      <div className="form-grid">
        <div className="form-field">
          <label htmlFor="card_limit">Сумма лимита</label>
          <input
            id="card_limit"
            type="number"
            min={limits.minAmount}
            max={limits.maxAmount}
            step="0.01"
            value={limit}
            onChange={(e) => {
              const next = e.target.value;
              setLimit(next);
              emit(next, gracePeriod, true);
            }}
          />
          <span className="field-hint">{amountHint(limits)}</span>
        </div>
        <fieldset className="form-field choice-group">
          <legend>Грейс-период</legend>
          <ChoiceButtons
            ariaLabel="Грейс-период"
            value={gracePeriod ? "yes" : "no"}
            onChange={(value) => {
              const next = value === "yes";
              setGracePeriod(next);
              emit(limit, next, true);
            }}
            options={[
              { value: "yes", label: "Да" },
              { value: "no", label: "Нет" },
            ]}
          />
        </fieldset>
      </div>
    </form>
  );
}

function IpotekaForm({
  product,
  limits,
  onFilterChange,
  onApplyValuesChange,
}: FormProps) {
  const defaultTerm = Math.min(
    limits.maxTerm,
    Math.max(limits.minTerm, 120),
  );
  const [propertyAmount, setPropertyAmount] = useState(String(limits.minAmount));
  const [downPayment, setDownPayment] = useState("");
  const [term, setTerm] = useState(String(defaultTerm));
  const [housingType, setHousingType] = useState<"SECONDARY" | "NEWBUILD">(
    "SECONDARY",
  );

  const loanAmount = useMemo(() => {
    const property = Number(propertyAmount);
    const pv = Number(downPayment);
    if (
      Number.isNaN(property) ||
      Number.isNaN(pv) ||
      downPayment.trim() === "" ||
      property <= 0 ||
      pv < 0 ||
      pv > property
    ) {
      return null;
    }
    return Math.round((property - pv + Number.EPSILON) * 100) / 100;
  }, [propertyAmount, downPayment]);

  const emit = (
    nextLoan: number | null,
    nextTerm: string,
    nextHousing: "SECONDARY" | "NEWBUILD",
    fromUser: boolean,
  ) => {
    onFilterChange(
      {
        amount: nextLoan,
        term: parseTerm(nextTerm),
        housingType: nextHousing,
      },
      fromUser,
    );
  };

  useEffect(() => {
    emit(loanAmount, term, housingType, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [product.id]);

  useEffect(() => {
    if (!limits.boundOfferId) return;
    const nextTerm = String(
      clamp(parseTerm(term) ?? limits.minTerm, limits.minTerm, limits.maxTerm),
    );
    setTerm(nextTerm);
    let loan = loanAmount;
    if (loan == null) {
      const target = limits.minAmount;
      const property = target / 0.8;
      const pv = property - target;
      setPropertyAmount(toMoneyString(property));
      setDownPayment(toMoneyString(pv));
      loan = target;
    } else {
      const target = clamp(loan, limits.minAmount, limits.maxAmount);
      if (target !== loan) {
        const property = Number(propertyAmount);
        if (Number.isFinite(property) && property > 0) {
          const newPv = Math.max(0, Math.round((property - target) * 100) / 100);
          setDownPayment(toMoneyString(newPv));
        } else {
          setPropertyAmount(toMoneyString(target / 0.8));
          setDownPayment(toMoneyString(target / 0.8 - target));
        }
        loan = target;
      }
    }
    emit(loan, nextTerm, housingType, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [limits.boundOfferId, limits.minAmount, limits.maxAmount, limits.minTerm, limits.maxTerm]);

  useEffect(() => {
    if (limits.preferredAmount == null && limits.preferredTerm == null) return;
    if (limits.preferredTerm != null) {
      const nextTerm = String(
        Math.min(limits.maxTerm, Math.max(limits.minTerm, limits.preferredTerm)),
      );
      setTerm(nextTerm);
    }
    if (limits.preferredAmount != null) {
      const target = Number(limits.preferredAmount);
      if (Number.isFinite(target)) {
        const property = target / 0.8;
        const pv = property - target;
        setPropertyAmount(toMoneyString(property));
        setDownPayment(toMoneyString(pv));
        emit(
          target,
          limits.preferredTerm != null ? String(limits.preferredTerm) : term,
          housingType,
          true,
        );
      }
    } else if (limits.preferredTerm != null) {
      emit(loanAmount, String(limits.preferredTerm), housingType, true);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [limits.preferredAmount, limits.preferredTerm]);

  useEffect(() => {
    const termNum = parseTerm(term);
    onApplyValuesChange({
      amount: loanAmount == null ? "" : String(loanAmount),
      term: termNum ?? defaultTerm,
      property_amount: propertyAmount,
      down_payment: downPayment,
      property_kind: housingType,
      ready:
        loanAmount != null &&
        loanAmount > 0 &&
        amountInRange(String(loanAmount), limits) &&
        termInRange(term, limits),
    });
  }, [
    loanAmount,
    propertyAmount,
    downPayment,
    housingType,
    term,
    defaultTerm,
    limits,
    onApplyValuesChange,
  ]);

  return (
    <form className="product-form" onSubmit={(e) => e.preventDefault()}>
      <div className="form-grid">
        <div className="form-field">
          <label htmlFor="property_amount">Сумма недвижимости</label>
          <input
            id="property_amount"
            type="number"
            min={0}
            step="0.01"
            value={propertyAmount}
            onChange={(e) => {
              const next = e.target.value;
              setPropertyAmount(next);
              const property = Number(next);
              const pv = Number(downPayment);
              const loan =
                downPayment.trim() !== "" &&
                Number.isFinite(property) &&
                Number.isFinite(pv) &&
                property > 0 &&
                pv >= 0 &&
                pv <= property
                  ? Math.round((property - pv + Number.EPSILON) * 100) / 100
                  : null;
              emit(loan, term, housingType, true);
            }}
          />
        </div>
        <div className="form-field">
          <label htmlFor="down_payment">ПВ</label>
          <input
            id="down_payment"
            type="number"
            min={0}
            step="0.01"
            value={downPayment}
            onChange={(e) => {
              const next = e.target.value;
              setDownPayment(next);
              const property = Number(propertyAmount);
              const pv = Number(next);
              const loan =
                next.trim() !== "" &&
                Number.isFinite(property) &&
                Number.isFinite(pv) &&
                property > 0 &&
                pv >= 0 &&
                pv <= property
                  ? Math.round((property - pv + Number.EPSILON) * 100) / 100
                  : null;
              emit(loan, term, housingType, true);
            }}
          />
        </div>
        <div className="form-field">
          <label htmlFor="loan_amount_ro">Сумма кредита</label>
          <input
            id="loan_amount_ro"
            type="text"
            readOnly
            value={loanAmount == null ? "" : String(loanAmount)}
            placeholder="—"
          />
          <span className="field-hint">
            {loanAmount != null
              ? `${formatMoney(loanAmount)} · лимит ${formatMoney(limits.minAmount)}–${formatMoney(limits.maxAmount)}`
              : "недвижимость − ПВ"}
          </span>
        </div>
        <div className="form-field">
          <label htmlFor="ipoteka_term">Срок (мес.)</label>
          <input
            id="ipoteka_term"
            type="number"
            min={limits.minTerm}
            max={limits.maxTerm}
            value={term}
            onChange={(e) => {
              const next = e.target.value;
              setTerm(next);
              emit(loanAmount, next, housingType, true);
            }}
          />
          <span className="field-hint">{termHint(limits, "мес.")}</span>
        </div>
        <fieldset className="form-field choice-group">
          <legend>Тип жилья</legend>
          <ChoiceButtons
            ariaLabel="Тип жилья"
            value={housingType}
            onChange={(value) => {
              setHousingType(value);
              emit(loanAmount, term, value, true);
            }}
            options={[
              { value: "SECONDARY", label: "Вторичка" },
              { value: "NEWBUILD", label: "Новостройка" },
            ]}
          />
        </fieldset>
      </div>
    </form>
  );
}
