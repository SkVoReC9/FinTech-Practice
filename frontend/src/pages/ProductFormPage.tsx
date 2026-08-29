import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  createApplication,
  submitApplication,
  type ApplicationCreate,
} from "../api/applications";
import { listProducts, type Product } from "../api/products";
import { ApplicationAccepted } from "../components/ApplicationAccepted";
import { AuthModal } from "../components/AuthModal";
import { BankOffers } from "../components/BankOffers";
import { ChoiceButtons, ToggleButtons } from "../components/ChoiceButtons";
import type { OfferFormFilter } from "../lib/bankOffers";
import {
  approximateMonthlyPayment,
  displayName,
  formatMoney,
  midAnnualRate,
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

  const handleFilterChange = (filter: OfferFormFilter, fromUser: boolean) => {
    setOfferFilter(filter);
    if (fromUser) setFilterActive(true);
  };

  async function submitApplication(session: Session, values: ProductApplyValues) {
    if (!product) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      const payload: ApplicationCreate = {
        client_id: session.clientId,
        product_id: product.id,
        amount: toMoneyString(values.amount),
        term: values.term,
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
      const submitted = await submitApplication(app.id);
      logger.info("ui_application_created", {
        applicationId: submitted.id,
        productId: product.id,
        clientId: session.clientId,
        status: submitted.status,
      });
      setAcceptedId(submitted.id);
    } catch (err) {
      setSubmitError(
        err instanceof Error ? err.message : "Не удалось создать заявку",
      );
    } finally {
      setSubmitting(false);
    }
  }

  function handleApplyClick() {
    if (!applyValues?.ready) {
      setSubmitError("Заполните параметры продукта перед оформлением.");
      return;
    }
    setSubmitError(null);
    const session = getSession();
    if (session) {
      void submitApplication(session, applyValues);
      return;
    }
    setAuthOpen(true);
  }

  function handleAuthenticated(session: Session) {
    setAuthOpen(false);
    if (!applyValues?.ready) {
      setSubmitError("Заполните параметры продукта перед оформлением.");
      return;
    }
    void submitApplication(session, applyValues);
  }

  if (loading) {
    return <p className="status-line">Загрузка продукта…</p>;
  }

  if (loadError) {
    return (
      <section className="panel">
        <div className="error-box">{loadError}</div>
        <p className="form-back">
          <Link to="/">← К каталогу</Link>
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
          <Link to="/">← К каталогу</Link>
        </p>
      </section>
    );
  }

  if (acceptedId) {
    return (
      <ApplicationAccepted
        applicationId={acceptedId}
        onBack={() => navigate("/")}
      />
    );
  }

  return (
    <>
      <section className="panel product-form-page" aria-label="Параметры продукта">
        <p className="form-back">
          <Link to="/">← К каталогу</Link>
        </p>
        <h2>{displayName(product)}</h2>
        <p className="panel-lead">
          Укажите параметры и оформите заявку. Если вы ещё не вошли — откроется
          форма входа или регистрации.
        </p>
        <ProductSpecificForm
          product={product}
          onFilterChange={handleFilterChange}
          onApplyValuesChange={setApplyValues}
        />
        {submitError ? <div className="error-box">{submitError}</div> : null}
        <div className="form-actions">
          <button
            type="button"
            className="btn"
            disabled={submitting || !applyValues?.ready}
            onClick={handleApplyClick}
          >
            {submitting ? "Отправка…" : "Оформить заявку"}
          </button>
        </div>
      </section>
      <BankOffers
        product={product}
        filter={offerFilter}
        filterActive={filterActive}
      />
      <AuthModal
        open={authOpen}
        onClose={() => {
          if (!submitting) setAuthOpen(false);
        }}
        onAuthenticated={handleAuthenticated}
      />
    </>
  );
}

type FormProps = {
  product: Product;
  onFilterChange: (filter: OfferFormFilter, fromUser: boolean) => void;
  onApplyValuesChange: (values: ProductApplyValues) => void;
};

function ProductSpecificForm({
  product,
  onFilterChange,
  onApplyValuesChange,
}: FormProps) {
  if (isAutocredit(product)) {
    return (
      <AutocreditForm
        product={product}
        onFilterChange={onFilterChange}
        onApplyValuesChange={onApplyValuesChange}
      />
    );
  }
  switch (product.code) {
    case "CONSUMER_CREDIT":
      return (
        <ConsumerCreditForm
          product={product}
          onFilterChange={onFilterChange}
          onApplyValuesChange={onApplyValuesChange}
        />
      );
    case "MICRO_LOAN":
      return (
        <MicroLoanForm
          product={product}
          onFilterChange={onFilterChange}
          onApplyValuesChange={onApplyValuesChange}
        />
      );
    case "CREDIT_CARD":
      return (
        <CreditCardForm
          product={product}
          onFilterChange={onFilterChange}
          onApplyValuesChange={onApplyValuesChange}
        />
      );
    case "IPOTEKA":
      return (
        <IpotekaForm
          product={product}
          onFilterChange={onFilterChange}
          onApplyValuesChange={onApplyValuesChange}
        />
      );
    default:
      switch (product.product_type) {
        case "CREDIT":
          return (
            <ConsumerCreditForm
              product={product}
              onFilterChange={onFilterChange}
              onApplyValuesChange={onApplyValuesChange}
            />
          );
        case "LOAN":
          return (
            <MicroLoanForm
              product={product}
              onFilterChange={onFilterChange}
              onApplyValuesChange={onApplyValuesChange}
            />
          );
        case "CARD":
          return (
            <CreditCardForm
              product={product}
              onFilterChange={onFilterChange}
              onApplyValuesChange={onApplyValuesChange}
            />
          );
        case "IPOTEKA":
          return (
            <IpotekaForm
              product={product}
              onFilterChange={onFilterChange}
              onApplyValuesChange={onApplyValuesChange}
            />
          );
        default:
          return (
            <p className="status-line">Форма для этого продукта пока не настроена.</p>
          );
      }
  }
}

function amountHint(product: Product): string {
  return `${formatMoney(product.min_amount)} – ${formatMoney(product.max_amount)}`;
}

function amountInRange(raw: string, product: Product): boolean {
  const n = parseAmount(raw);
  if (n == null) return false;
  const min = Number(product.min_amount);
  const max = Number(product.max_amount);
  return n >= min && n <= max;
}

function termInRange(raw: string, product: Product): boolean {
  const n = parseTerm(raw);
  if (n == null) return false;
  return n >= product.min_term && n <= product.max_term;
}

function ConsumerCreditForm({
  product,
  onFilterChange,
  onApplyValuesChange,
}: FormProps) {
  const [amount, setAmount] = useState(product.min_amount);
  const [term, setTerm] = useState(String(product.min_term));

  const emit = (nextAmount: string, nextTerm: string, fromUser: boolean) => {
    onFilterChange(
      { amount: parseAmount(nextAmount), term: parseTerm(nextTerm) },
      fromUser,
    );
  };

  useEffect(() => {
    const termNum = parseTerm(term);
    onApplyValuesChange({
      amount,
      term: termNum ?? product.min_term,
      ready: amountInRange(amount, product) && termInRange(term, product),
    });
  }, [amount, term, product, onApplyValuesChange]);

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
            min={Number(product.min_amount)}
            max={Number(product.max_amount)}
            step="0.01"
            value={amount}
            onChange={(e) => {
              const next = e.target.value;
              setAmount(next);
              emit(next, term, true);
            }}
          />
          <span className="field-hint">{amountHint(product)}</span>
        </div>
        <div className="form-field">
          <label htmlFor="credit_term">Срок (мес.)</label>
          <input
            id="credit_term"
            type="number"
            min={product.min_term}
            max={product.max_term}
            value={term}
            onChange={(e) => {
              const next = e.target.value;
              setTerm(next);
              emit(amount, next, true);
            }}
          />
          <span className="field-hint">
            {product.min_term}–{product.max_term} мес.
          </span>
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
  onFilterChange,
  onApplyValuesChange,
}: FormProps) {
  const [amount, setAmount] = useState(product.min_amount);
  const [term, setTerm] = useState(String(product.min_term));

  const emit = (nextAmount: string, nextTerm: string, fromUser: boolean) => {
    onFilterChange(
      { amount: parseAmount(nextAmount), term: parseTerm(nextTerm) },
      fromUser,
    );
  };

  useEffect(() => {
    const termNum = parseTerm(term);
    onApplyValuesChange({
      amount,
      term: termNum ?? product.min_term,
      ready: amountInRange(amount, product) && termInRange(term, product),
    });
  }, [amount, term, product, onApplyValuesChange]);

  return (
    <form className="product-form" onSubmit={(e) => e.preventDefault()}>
      <div className="form-grid">
        <div className="form-field">
          <label htmlFor="loan_amount">Сумма займа</label>
          <input
            id="loan_amount"
            type="number"
            min={Number(product.min_amount)}
            max={Number(product.max_amount)}
            step="0.01"
            value={amount}
            onChange={(e) => {
              const next = e.target.value;
              setAmount(next);
              emit(next, term, true);
            }}
          />
          <span className="field-hint">{amountHint(product)}</span>
        </div>
        <div className="form-field">
          <label htmlFor="loan_term">Срок (дн.)</label>
          <input
            id="loan_term"
            type="number"
            min={product.min_term}
            max={product.max_term}
            value={term}
            onChange={(e) => {
              const next = e.target.value;
              setTerm(next);
              emit(amount, next, true);
            }}
          />
          <span className="field-hint">
            {product.min_term}–{product.max_term} дн.
          </span>
        </div>
      </div>
    </form>
  );
}

function AutocreditForm({
  product,
  onFilterChange,
  onApplyValuesChange,
}: FormProps) {
  const [amount, setAmount] = useState(product.min_amount);
  const [term, setTerm] = useState(String(product.min_term));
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
    const termNum = parseTerm(term);
    onApplyValuesChange({
      amount,
      term: termNum ?? product.min_term,
      car_condition: carCondition,
      insurance_osago: insuranceOsago,
      insurance_kasko: insuranceKasko,
      ready: amountInRange(amount, product) && termInRange(term, product),
    });
  }, [
    amount,
    term,
    carCondition,
    insuranceOsago,
    insuranceKasko,
    product,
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
            min={Number(product.min_amount)}
            max={Number(product.max_amount)}
            step="0.01"
            value={amount}
            onChange={(e) => {
              const next = e.target.value;
              setAmount(next);
              emit(next, term, carCondition, true);
            }}
          />
          <span className="field-hint">{amountHint(product)}</span>
        </div>
        <div className="form-field">
          <label htmlFor="auto_term">Срок (мес.)</label>
          <input
            id="auto_term"
            type="number"
            min={product.min_term}
            max={product.max_term}
            value={term}
            onChange={(e) => {
              const next = e.target.value;
              setTerm(next);
              emit(amount, next, carCondition, true);
            }}
          />
          <span className="field-hint">
            {product.min_term}–{product.max_term} мес.
          </span>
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
  onFilterChange,
  onApplyValuesChange,
}: FormProps) {
  const [limit, setLimit] = useState(product.min_amount);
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
    onApplyValuesChange({
      amount: limit,
      term: product.min_term,
      grace_period: gracePeriod,
      ready: amountInRange(limit, product),
    });
  }, [limit, gracePeriod, product, onApplyValuesChange]);

  return (
    <form className="product-form" onSubmit={(e) => e.preventDefault()}>
      <div className="form-grid">
        <div className="form-field">
          <label htmlFor="card_limit">Сумма лимита</label>
          <input
            id="card_limit"
            type="number"
            min={Number(product.min_amount)}
            max={Number(product.max_amount)}
            step="0.01"
            value={limit}
            onChange={(e) => {
              const next = e.target.value;
              setLimit(next);
              emit(next, gracePeriod, true);
            }}
          />
          <span className="field-hint">{amountHint(product)}</span>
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
  onFilterChange,
  onApplyValuesChange,
}: FormProps) {
  const [propertyAmount, setPropertyAmount] = useState(product.min_amount);
  const [downPayment, setDownPayment] = useState("");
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
    nextHousing: "SECONDARY" | "NEWBUILD",
    fromUser: boolean,
  ) => {
    onFilterChange(
      { amount: nextLoan, term: null, housingType: nextHousing },
      fromUser,
    );
  };

  useEffect(() => {
    onApplyValuesChange({
      amount: loanAmount == null ? "" : String(loanAmount),
      term: product.min_term,
      property_amount: propertyAmount,
      down_payment: downPayment,
      property_kind: housingType,
      ready:
        loanAmount != null &&
        loanAmount > 0 &&
        amountInRange(String(loanAmount), product),
    });
  }, [
    loanAmount,
    propertyAmount,
    downPayment,
    housingType,
    product,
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
              emit(loan, housingType, true);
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
              emit(loan, housingType, true);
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
            {loanAmount != null ? formatMoney(loanAmount) : "недвижимость − ПВ"}
          </span>
        </div>
        <fieldset className="form-field choice-group">
          <legend>Тип жилья</legend>
          <ChoiceButtons
            ariaLabel="Тип жилья"
            value={housingType}
            onChange={(value) => {
              setHousingType(value);
              emit(loanAmount, value, true);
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
