import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  listUserApplications,
  type ApplicationOut,
} from "../api/applications";
import { getUser, topUpPaymentBalance, type UserOut } from "../api/users";
import { listProducts, type Product } from "../api/products";
import { AuthModal } from "../components/AuthModal";
import { CardTopUpForm } from "../components/CardTopUpForm";
import { formatMoney, formatRate } from "../lib/productDisplay";
import { useSession } from "../lib/useSession";

const STATUS_LABEL: Record<string, string> = {
  DRAFT: "Черновик",
  SUBMITTED: "Принята в работу",
  IN_CHECK: "Проверка данных",
  SCORING: "Скоринг",
  CLARIFICATION: "Нужны документы",
  PENDING_DOCUMENTS: "Документы по ипотеке",
  APPROVED: "Одобрена",
  DEPOSIT_LOAN: "Деньги выданы",
  REJECTED: "Отклонена",
  REJECTED_BY_USER: "Отказ клиента",
};

type ProductTypeFilter = "ALL" | "CREDIT" | "LOAN" | "CARD" | "IPOTEKA" | "AUTOCREDIT";
type StatusFilter = "ALL" | keyof typeof STATUS_LABEL;

const TYPE_TABS: { id: ProductTypeFilter; label: string }[] = [
  { id: "ALL", label: "Все" },
  { id: "CREDIT", label: "Кредиты" },
  { id: "LOAN", label: "Займы" },
  { id: "CARD", label: "Карты" },
  { id: "IPOTEKA", label: "Ипотека" },
  { id: "AUTOCREDIT", label: "Автокредит" },
];

const STATUS_OPTIONS: { id: StatusFilter; label: string }[] = [
  { id: "ALL", label: "Все статусы" },
  ...Object.entries(STATUS_LABEL).map(([id, label]) => ({
    id: id as StatusFilter,
    label,
  })),
];

function appProductType(app: ApplicationOut, products: Record<string, Product>): string {
  return (
    app.offer_snapshot?.product_type ??
    products[app.product_id]?.product_type ??
    ""
  );
}

function appTitle(app: ApplicationOut, products: Record<string, Product>): string {
  if (app.offer_snapshot) {
    return `${app.offer_snapshot.lender_name}: ${app.offer_snapshot.title}`;
  }
  return products[app.product_id]?.name ?? app.product_id;
}

export function ProfilePage() {
  const { session } = useSession();
  const navigate = useNavigate();
  const [authOpen, setAuthOpen] = useState(false);
  const [items, setItems] = useState<ApplicationOut[]>([]);
  const [products, setProducts] = useState<Record<string, Product>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [typeFilter, setTypeFilter] = useState<ProductTypeFilter>("ALL");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("ALL");
  const [amountMin, setAmountMin] = useState("");
  const [amountMax, setAmountMax] = useState("");
  const [user, setUser] = useState<UserOut | null>(null);
  const [showTopUp, setShowTopUp] = useState(false);
  const [topUpBusy, setTopUpBusy] = useState(false);


  useEffect(() => {
    if (!session) {
      setAuthOpen(true);
      return;
    }
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError(null);
      try {
        const [apps, productList, profile] = await Promise.all([
          listUserApplications(session.userId),
          listProducts(),
          getUser(session.userId),
        ]);
        if (cancelled) return;
        setItems(apps);
        setProducts(Object.fromEntries(productList.map((p) => [p.id, p])));
        setUser(profile);
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Ошибка загрузки");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [session]);

  const filtered = useMemo(() => {
    const min = amountMin.trim() === "" ? null : Number(amountMin);
    const max = amountMax.trim() === "" ? null : Number(amountMax);
    return items.filter((app) => {
      if (typeFilter !== "ALL" && appProductType(app, products) !== typeFilter) {
        return false;
      }
      if (statusFilter !== "ALL" && app.status !== statusFilter) {
        return false;
      }
      const amount = Number(app.amount);
      if (min != null && Number.isFinite(min) && !(amount >= min)) return false;
      if (max != null && Number.isFinite(max) && !(amount <= max)) return false;
      return true;
    });
  }, [items, products, typeFilter, statusFilter, amountMin, amountMax]);

  if (!session) {
    return (
      <section className="panel">
        <h2>Личный кабинет</h2>
        <p className="muted">Войдите, чтобы увидеть свои заявки.</p>
        <AuthModal
          open={authOpen}
          onClose={() => {
            setAuthOpen(false);
            if (!session) navigate("/");
          }}
          onAuthenticated={() => setAuthOpen(false)}
        />
      </section>
    );
  }

  return (
    <section className="panel profile-page">
      <div className="profile-head">
        <div>
          <h2>Личный кабинет</h2>
          <p className="muted">
            {session.fullName} · {session.email}
          </p>
        </div>
        <div className="profile-head-side">
          {user ? (
            <div className="balance-pair" aria-label="Балансы">
              <div className="balance-chip">
                <span className="balance-label">Кредитный</span>
                <strong>{formatMoney(user.balance)}</strong>
              </div>
              <div
                className={`balance-chip${
                  Number(user.payment_balance) < 0 ? " balance-chip-negative" : ""
                }`}
              >
                <span className="balance-label">Платёжный</span>
                <button
                  type="button"
                  className="balance-chip-btn"
                  onClick={() => setShowTopUp((v) => !v)}
                  title="Пополнить платёжный баланс"
                >
                  <strong>{formatMoney(user.payment_balance)}</strong>
                </button>
              </div>
            </div>
          ) : null}
          <Link to="/" className="btn btn-ghost">
            К каталогу
          </Link>
        </div>
      </div>

      {showTopUp && session ? (
        <div className="topup-panel">
          <div className="topup-panel-head">
            <h4>Пополнение платёжного баланса</h4>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => setShowTopUp(false)}
            >
              Закрыть
            </button>
          </div>
          <CardTopUpForm
            busy={topUpBusy}
            onSuccess={async (amount) => {
              setTopUpBusy(true);
              try {
                const updated = await topUpPaymentBalance(session.userId, amount);
                setUser(updated);
                setShowTopUp(false);
              } finally {
                setTopUpBusy(false);
              }
            }}
          />
        </div>
      ) : null}

      <h3 className="profile-section-title">Мои заявки</h3>

      <div className="profile-filters" aria-label="Фильтры заявок">
        <div className="profile-filter-tabs" role="tablist" aria-label="Тип продукта">
          {TYPE_TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={typeFilter === tab.id}
              className={`filter-chip${typeFilter === tab.id ? " filter-chip-active" : ""}`}
              onClick={() => setTypeFilter(tab.id)}
            >
              {tab.label}
            </button>
          ))}
        </div>
        <div className="profile-filter-row">
          <div className="form-field">
            <label htmlFor="filter_status">Статус</label>
            <select
              id="filter_status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value as StatusFilter)}
            >
              {STATUS_OPTIONS.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
          <div className="form-field">
            <label htmlFor="filter_amount_min">Сумма от</label>
            <input
              id="filter_amount_min"
              type="number"
              min={0}
              step="0.01"
              value={amountMin}
              onChange={(e) => setAmountMin(e.target.value)}
              placeholder="0"
            />
          </div>
          <div className="form-field">
            <label htmlFor="filter_amount_max">Сумма до</label>
            <input
              id="filter_amount_max"
              type="number"
              min={0}
              step="0.01"
              value={amountMax}
              onChange={(e) => setAmountMax(e.target.value)}
              placeholder="∞"
            />
          </div>
        </div>
      </div>

      {loading ? <p className="muted">Загрузка…</p> : null}
      {error ? <div className="error-box">{error}</div> : null}
      {!loading && !error && items.length === 0 ? (
        <p className="muted">Заявок пока нет. Оформите продукт в каталоге.</p>
      ) : null}
      {!loading && !error && items.length > 0 && filtered.length === 0 ? (
        <p className="muted">Нет заявок по выбранным фильтрам.</p>
      ) : null}

      <ul className="app-list">
        {filtered.map((app) => {
          const snap = app.offer_snapshot;
          const title = appTitle(app, products);
          const productLabel = snap?.product_name;
          return (
            <li key={app.id}>
              <Link
                to={`/profile/applications/${app.id}`}
                className="app-list-item"
              >
                <div className="app-list-main">
                  <strong>{title}</strong>
                  {productLabel ? (
                    <span className="muted app-list-product">{productLabel}</span>
                  ) : null}
                  <span className="muted">
                    {formatMoney(app.amount)} · {app.term}{" "}
                    {snap?.term_unit === "DAY" ? "дн." : "мес."}
                    {snap
                      ? ` · ${formatRate(snap.rate_from)}–${formatRate(snap.rate_to)}%`
                      : ""}
                  </span>
                </div>
                <span className={`status-pill status-${app.status.toLowerCase()}`}>
                  {STATUS_LABEL[app.status] ?? app.status}
                </span>
              </Link>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
