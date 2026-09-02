import { useState, type FormEvent } from "react";
import { createApplication } from "../api/applications";
import { createClient } from "../api/clients";
import type { Product } from "../api/products";
import { logger } from "../lib/logger";

type Props = {
  product: Product;
  onCancel: () => void;
  onAccepted: () => void;
};

export function ApplicationForm({ product, onCancel, onAccepted }: Props) {
  const [fullName, setFullName] = useState("");
  const [age, setAge] = useState("35");
  const [income, setIncome] = useState("100000.00");
  const [currentLoad, setCurrentLoad] = useState("10000.00");
  const [creditRating, setCreditRating] = useState("700");
  const [amount, setAmount] = useState(product.min_amount);
  const [term, setTerm] = useState(String(product.min_term));
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const client = await createClient({
        full_name: fullName.trim(),
        age: Number(age),
        income,
        current_load: currentLoad,
        credit_rating: Number(creditRating),
      });
      await createApplication({
        client_id: client.id,
        product_id: product.id,
        amount,
        term: Number(term),
        offer_snapshot: {
          offer_id: `legacy-${product.code}`,
          title: product.name,
          lender_kind: product.product_type === "LOAN" ? "mfo" : "bank",
          lender_id: "sber",
          lender_name: "Legacy",
          rate_from: product.min_annual_rate,
          rate_to: product.max_annual_rate,
          amount_from: product.min_amount,
          amount_to: product.max_amount,
          term_from: product.min_term,
          term_to: product.max_term,
          term_unit: product.term_unit === "DAY" ? "DAY" : "MONTH",
          note: null,
          badge: null,
          product_code: product.code,
          product_type: product.product_type,
          product_name: product.name,
          product_description: product.name,
          product_min_amount: product.min_amount,
          product_max_amount: product.max_amount,
          product_min_term: product.min_term,
          product_max_term: product.max_term,
          product_term_unit: product.term_unit === "DAY" ? "DAY" : "MONTH",
          product_min_annual_rate: product.min_annual_rate,
          product_max_annual_rate: product.max_annual_rate,
        },
      });
      logger.info("ui_application_created", {
        productId: product.id,
        clientId: client.id,
      });
      onAccepted();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось отправить заявку");
    } finally {
      setSubmitting(false);
    }
  }

  const productTitle =
    product.code === "CONSUMER_CREDIT"
      ? "Потребительский кредит"
      : product.code === "MICRO_LOAN"
        ? "Микрозайм"
        : product.code === "CREDIT_CARD"
          ? "Кредитная карта"
          : product.code === "IPOTEKA"
            ? "Ипотека"
            : product.name;

  return (
    <section className="panel" aria-label="Оформление заявки">
      <h2>Оформление заявки</h2>
      <p className="panel-lead">Продукт: {productTitle}</p>
      <form onSubmit={handleSubmit}>
        <div className="form-grid">
          <div className="form-field full">
            <label htmlFor="full_name">ФИО</label>
            <input
              id="full_name"
              required
              minLength={1}
              maxLength={256}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="age">Возраст</label>
            <input
              id="age"
              type="number"
              required
              min={0}
              max={150}
              value={age}
              onChange={(e) => setAge(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="credit_rating">Кредитный рейтинг</label>
            <input
              id="credit_rating"
              type="number"
              required
              min={0}
              max={1000}
              value={creditRating}
              onChange={(e) => setCreditRating(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="income">Доход</label>
            <input
              id="income"
              required
              value={income}
              onChange={(e) => setIncome(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="current_load">Текущая нагрузка</label>
            <input
              id="current_load"
              required
              value={currentLoad}
              onChange={(e) => setCurrentLoad(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="amount">Сумма</label>
            <input
              id="amount"
              required
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="term">
              Срок ({product.term_unit === "MONTH" ? "месяцы" : "дни"})
            </label>
            <input
              id="term"
              type="number"
              required
              min={product.min_term}
              max={product.max_term}
              value={term}
              onChange={(e) => setTerm(e.target.value)}
            />
          </div>
        </div>
        {error ? <div className="error-box">{error}</div> : null}
        <div className="form-actions">
          <button type="submit" className="btn" disabled={submitting}>
            {submitting ? "Отправка…" : "Отправить заявку"}
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={onCancel}
            disabled={submitting}
          >
            Назад
          </button>
        </div>
      </form>
    </section>
  );
}
