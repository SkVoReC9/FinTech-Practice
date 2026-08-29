import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  confirmDocuments,
  declineDocuments,
  getApplication,
  submitApplication,
  submitClarificationFiles,
  submitObligationsClarification,
  type ApplicationOut,
} from "../api/applications";
import { listProducts, type Product } from "../api/products";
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

const POLL_MS = 2500;

export function ApplicationDetailPage() {
  const { applicationId } = useParams<{ applicationId: string }>();
  const { session } = useSession();
  const navigate = useNavigate();
  const [app, setApp] = useState<ApplicationOut | null>(null);
  const [product, setProduct] = useState<Product | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [payments, setPayments] = useState("");
  const [oblCount, setOblCount] = useState("1");
  const [workFile, setWorkFile] = useState<File | null>(null);
  const [ndflFile, setNdflFile] = useState<File | null>(null);
  const [collateralFile, setCollateralFile] = useState<File | null>(null);
  const [egrnFile, setEgrnFile] = useState<File | null>(null);

  const load = useCallback(async () => {
    if (!applicationId) return;
    const data = await getApplication(applicationId);
    setApp(data);
    const products = await listProducts();
    setProduct(products.find((p) => p.id === data.product_id) ?? null);
  }, [applicationId]);

  useEffect(() => {
    if (!session) {
      navigate("/profile");
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        await load();
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Ошибка загрузки");
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [session, load, navigate]);

  useEffect(() => {
    if (!app) return;
    const active = ["SUBMITTED", "IN_CHECK", "SCORING"].includes(app.status);
    if (!active) return;
    const t = window.setInterval(() => {
      void load().catch(() => undefined);
    }, POLL_MS);
    return () => window.clearInterval(t);
  }, [app, load]);

  async function onSubmitDraft() {
    if (!app) return;
    setBusy(true);
    setActionError(null);
    try {
      const updated = await submitApplication(app.id);
      setApp(updated);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Ошибка отправки");
    } finally {
      setBusy(false);
    }
  }

  async function onObligations(e: FormEvent) {
    e.preventDefault();
    if (!app) return;
    setBusy(true);
    setActionError(null);
    try {
      const updated = await submitObligationsClarification(app.id, {
        monthly_payments: Number(payments).toFixed(2),
        obligations_count: Number(oblCount),
      });
      setApp(updated);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Ошибка");
    } finally {
      setBusy(false);
    }
  }

  async function onFiles(
    items: { role: string; file: File }[],
  ) {
    if (!app) return;
    setBusy(true);
    setActionError(null);
    try {
      const updated = await submitClarificationFiles(app.id, items);
      setApp(updated);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Ошибка загрузки");
    } finally {
      setBusy(false);
    }
  }

  if (error) {
    return (
      <section className="panel">
        <div className="error-box">{error}</div>
        <Link to="/profile">К списку заявок</Link>
      </section>
    );
  }

  if (!app) {
    return (
      <section className="panel">
        <p className="muted">Загрузка заявки…</p>
      </section>
    );
  }

  return (
    <section className="panel application-detail">
      <div className="profile-head">
        <div>
          <p className="muted">
            <Link to="/profile">← Мои заявки</Link>
          </p>
          <h2>{product?.name ?? "Заявка"}</h2>
          <p className="muted">
            ID: <code>{app.id}</code>
          </p>
        </div>
        <span className={`status-pill status-${app.status.toLowerCase()}`}>
          {STATUS_LABEL[app.status] ?? app.status}
        </span>
      </div>

      <dl className="detail-grid">
        <div>
          <dt>Сумма</dt>
          <dd>{formatMoney(app.amount)}</dd>
        </div>
        <div>
          <dt>Срок</dt>
          <dd>{app.term}</dd>
        </div>
        {app.annual_rate ? (
          <div>
            <dt>Ставка</dt>
            <dd>{app.annual_rate}%</dd>
          </div>
        ) : null}
        {app.future_monthly ? (
          <div>
            <dt>Платёж (оценка)</dt>
            <dd>{formatMoney(app.future_monthly)}</dd>
          </div>
        ) : null}
      </dl>

      {app.decision_reasons && app.decision_reasons.length > 0 ? (
        <div className="reasons-box">
          <strong>Причины / сигналы</strong>
          <ul>
            {app.decision_reasons.map((r) => (
              <li key={r}>
                <code>{r}</code>
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      <h3 className="profile-section-title">Таймлайн статусов</h3>
      <ol className="status-timeline">
        {(app.events ?? []).map((ev) => (
          <li key={ev.id}>
            <span className="timeline-status">
              {STATUS_LABEL[ev.to_status] ?? ev.to_status}
            </span>
            <span className="muted timeline-meta">
              {new Date(ev.at).toLocaleString("ru-RU")}
              {ev.note ? ` · ${ev.note}` : ""}
            </span>
          </li>
        ))}
      </ol>

      {actionError ? <div className="error-box">{actionError}</div> : null}

      {app.status === "DRAFT" ? (
        <div className="form-actions">
          <button
            type="button"
            className="btn btn-primary"
            disabled={busy}
            onClick={() => void onSubmitDraft()}
          >
            Отправить в конвейер
          </button>
        </div>
      ) : null}

      {app.status === "CLARIFICATION" && app.clarification_type === "OBLIGATIONS" ? (
        <form className="clarify-block" onSubmit={(e) => void onObligations(e)}>
          <h3>Уточнение обязательств</h3>
          <p>{app.clarification_message}</p>
          <label>
            Ежемесячные платежи
            <input
              type="number"
              min={0}
              step="0.01"
              value={payments}
              onChange={(e) => setPayments(e.target.value)}
              required
            />
          </label>
          <label>
            Количество обязательств
            <input
              type="number"
              min={0}
              step={1}
              value={oblCount}
              onChange={(e) => setOblCount(e.target.value)}
              required
            />
          </label>
          <button type="submit" className="btn btn-primary" disabled={busy}>
            Отправить
          </button>
        </form>
      ) : null}

      {app.status === "CLARIFICATION" && app.clarification_type === "WORK_PROOF" ? (
        <form
          className="clarify-block"
          onSubmit={(e) => {
            e.preventDefault();
            if (!workFile) return;
            void onFiles([{ role: "work_proof", file: workFile }]);
          }}
        >
          <h3>Документы о работе</h3>
          <p>{app.clarification_message}</p>
          <p className="muted">Форматы: PDF, JPEG, Word (.doc/.docx)</p>
          <input
            type="file"
            accept=".pdf,.jpg,.jpeg,.doc,.docx,application/pdf,image/jpeg"
            onChange={(e) => setWorkFile(e.target.files?.[0] ?? null)}
            required
          />
          <button type="submit" className="btn btn-primary" disabled={busy || !workFile}>
            Загрузить
          </button>
        </form>
      ) : null}

      {app.status === "CLARIFICATION" && app.clarification_type === "NDFL_2" ? (
        <form
          className="clarify-block"
          onSubmit={(e) => {
            e.preventDefault();
            if (!ndflFile) return;
            void onFiles([{ role: "ndfl", file: ndflFile }]);
          }}
        >
          <h3>Справка 2-НДФЛ</h3>
          <p>{app.clarification_message}</p>
          <p className="muted">Форматы: PDF, Word (.doc/.docx)</p>
          <input
            type="file"
            accept=".pdf,.doc,.docx,application/pdf"
            onChange={(e) => setNdflFile(e.target.files?.[0] ?? null)}
            required
          />
          <button type="submit" className="btn btn-primary" disabled={busy || !ndflFile}>
            Загрузить
          </button>
        </form>
      ) : null}

      {app.status === "CLARIFICATION" &&
      app.clarification_type === "COLLATERAL_EGRN" ? (
        <form
          className="clarify-block"
          onSubmit={(e) => {
            e.preventDefault();
            if (!collateralFile || !egrnFile) return;
            void onFiles([
              { role: "collateral", file: collateralFile },
              { role: "egrn", file: egrnFile },
            ]);
          }}
        >
          <h3>Залог жилья и ЕГРН</h3>
          <p>{app.clarification_message}</p>
          <p className="muted">Форматы: PDF, JPEG, Word</p>
          <label>
            Документ по залогу
            <input
              type="file"
              accept=".pdf,.jpg,.jpeg,.doc,.docx"
              onChange={(e) => setCollateralFile(e.target.files?.[0] ?? null)}
              required
            />
          </label>
          <label>
            Выписка ЕГРН
            <input
              type="file"
              accept=".pdf,.jpg,.jpeg,.doc,.docx"
              onChange={(e) => setEgrnFile(e.target.files?.[0] ?? null)}
              required
            />
          </label>
          <button
            type="submit"
            className="btn btn-primary"
            disabled={busy || !collateralFile || !egrnFile}
          >
            Загрузить
          </button>
        </form>
      ) : null}

      {app.status === "PENDING_DOCUMENTS" ? (
        <div className="clarify-block">
          <h3>Документы по ипотеке</h3>
          <p className="muted">
            Срок:{" "}
            {app.documents_due_at
              ? new Date(app.documents_due_at).toLocaleString("ru-RU")
              : "—"}
          </p>
          <div className="form-actions">
            <button
              type="button"
              className="btn btn-primary"
              disabled={busy}
              onClick={() => {
                setBusy(true);
                void confirmDocuments(app.id)
                  .then(setApp)
                  .catch((err) =>
                    setActionError(
                      err instanceof Error ? err.message : "Ошибка",
                    ),
                  )
                  .finally(() => setBusy(false));
              }}
            >
              Подтвердить документы
            </button>
            <button
              type="button"
              className="btn btn-ghost"
              disabled={busy}
              onClick={() => {
                setBusy(true);
                void declineDocuments(app.id)
                  .then(setApp)
                  .catch((err) =>
                    setActionError(
                      err instanceof Error ? err.message : "Ошибка",
                    ),
                  )
                  .finally(() => setBusy(false));
              }}
            >
              Отклонить
            </button>
          </div>
        </div>
      ) : null}

      {(app.clarification_files ?? []).length > 0 ? (
        <div className="clarify-block">
          <h3>Загруженные файлы</h3>
          <ul>
            {app.clarification_files!.map((f) => (
              <li key={f.id}>
                <code>{f.role}</code>: {f.original_name}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </section>
  );
}
