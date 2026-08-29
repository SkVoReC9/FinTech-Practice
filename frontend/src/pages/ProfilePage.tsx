import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  listUserApplications,
  type ApplicationOut,
} from "../api/applications";
import { listProducts, type Product } from "../api/products";
import { AuthModal } from "../components/AuthModal";
import { formatMoney } from "../lib/productDisplay";
import { useSession } from "../lib/useSession";

const STATUS_LABEL: Record<string, string> = {
  DRAFT: "Черновик",
  SUBMITTED: "Принята в работу",
  IN_CHECK: "Проверка данных",
  SCORING: "Скоринг",
  CLARIFICATION: "Нужны документы",
  PENDING_DOCUMENTS: "Документы по ипотеке",
  APPROVED: "Одобрена",
  REJECTED: "Отклонена",
};

export function ProfilePage() {
  const { session } = useSession();
  const navigate = useNavigate();
  const [authOpen, setAuthOpen] = useState(false);
  const [items, setItems] = useState<ApplicationOut[]>([]);
  const [products, setProducts] = useState<Record<string, Product>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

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
        const [apps, productList] = await Promise.all([
          listUserApplications(session.userId),
          listProducts(),
        ]);
        if (cancelled) return;
        setItems(apps);
        setProducts(Object.fromEntries(productList.map((p) => [p.id, p])));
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
          onSuccess={() => setAuthOpen(false)}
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
        <Link to="/" className="btn btn-ghost">
          К каталогу
        </Link>
      </div>

      <h3 className="profile-section-title">Мои заявки</h3>
      {loading ? <p className="muted">Загрузка…</p> : null}
      {error ? <div className="error-box">{error}</div> : null}
      {!loading && !error && items.length === 0 ? (
        <p className="muted">Заявок пока нет. Оформите продукт в каталоге.</p>
      ) : null}

      <ul className="app-list">
        {items.map((app) => {
          const product = products[app.product_id];
          const title = product?.name ?? app.product_id;
          return (
            <li key={app.id}>
              <Link
                to={`/profile/applications/${app.id}`}
                className="app-list-item"
              >
                <div className="app-list-main">
                  <strong>{title}</strong>
                  <span className="muted">
                    {formatMoney(app.amount)} · {app.term} мес/дн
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
