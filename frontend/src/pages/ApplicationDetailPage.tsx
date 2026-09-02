import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  confirmDocuments,
  declineDocuments,
  disburseApplication,
  getApplication,
  refuseApplication,
  submitApplication,
  submitClarificationFiles,
  submitObligationsClarification,
  type ApplicationOut,
} from "../api/applications";
import {
  earlyRepayFromBalance,
  getContractByApplication,
  getEarlyRepaymentQuote,
  getSchedule,
  payFromBalance,
  type ContractOut,
  type EarlyRepaymentQuote,
  type ScheduleItem,
} from "../api/contracts";
import { getUser, topUpPaymentBalance, type UserOut } from "../api/users";
import { listProducts, type Product } from "../api/products";
import { CardTopUpForm } from "../components/CardTopUpForm";
import {
  ConveyorLoader,
  isConveyorActive,
} from "../components/ConveyorLoader";
import { formatMoney, formatRate } from "../lib/productDisplay";
import { useSession } from "../lib/useSession";

type RepayTab = "schedule" | "early";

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

const POLL_MS = 2000;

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
  const [contract, setContract] = useState<ContractOut | null>(null);
  const [schedule, setSchedule] = useState<ScheduleItem[]>([]);
  const [userBalances, setUserBalances] = useState<UserOut | null>(null);
  const [showTopUp, setShowTopUp] = useState(false);
  const [repayTab, setRepayTab] = useState<RepayTab>("schedule");
  const [earlyQuote, setEarlyQuote] = useState<EarlyRepaymentQuote | null>(null);
  const [earlyAmount, setEarlyAmount] = useState("");


  const load = useCallback(async () => {
    if (!applicationId) return;
    const data = await getApplication(applicationId);
    setApp(data);
    const products = await listProducts();
    setProduct(products.find((p) => p.id === data.product_id) ?? null);
    if (session?.userId) {
      const user = await getUser(session.userId);
      setUserBalances(user);
    }
    if (data.status === "DEPOSIT_LOAN") {
      try {
        const c = await getContractByApplication(applicationId);
        setContract(c);
        setSchedule(await getSchedule(c.id));
      } catch {
        setContract(null);
        setSchedule([]);
      }
    } else {
      setContract(null);
      setSchedule([]);
    }
  }, [applicationId, session?.userId]);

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
    if (!isConveyorActive(app.status)) return;
    const t = window.setInterval(() => {
      void load().catch(() => undefined);
    }, POLL_MS);
    return () => window.clearInterval(t);
  }, [app, load]);

  useEffect(() => {
    if (repayTab !== "early" || !contract || app?.status !== "DEPOSIT_LOAN") {
      return;
    }
    void loadEarlyQuote();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- refresh quote on tab/contract
  }, [repayTab, contract?.id, app?.status]);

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

  async function onDisburse() {
    if (!app) return;
    setBusy(true);
    setActionError(null);
    try {
      await disburseApplication(app.id);
      await load();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Ошибка выдачи");
    } finally {
      setBusy(false);
    }
  }

  async function onRefuse() {
    if (!app) return;
    setBusy(true);
    setActionError(null);
    try {
      const updated = await refuseApplication(app.id);
      setApp(updated);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Ошибка отказа");
    } finally {
      setBusy(false);
    }
  }

  async function onTopUp(amount: string) {
    if (!session) return;
    const updated = await topUpPaymentBalance(session.userId, amount);
    setUserBalances(updated);
    setShowTopUp(false);
  }

  function needsTopUp(needed: number): boolean {
    const bal = Number(userBalances?.payment_balance ?? 0);
    return !(bal >= needed);
  }

  async function onPayInstallment(item: ScheduleItem) {
    if (!session || !contract) return;
    const due = Number(
      item.remaining_due ??
        Number(item.payment_amount) - Number(item.paid_amount),
    );
    if (!(due > 0)) return;
    if (needsTopUp(due)) {
      setShowTopUp(true);
      setActionError(
        `Недостаточно платёжного баланса (нужно ${formatMoney(due.toFixed(2))}). Пополните баланс.`,
      );
      return;
    }
    setBusy(true);
    setActionError(null);
    try {
      await payFromBalance(contract.id, {
        amount: due.toFixed(2),
        user_id: session.userId,
      });
      await load();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Ошибка оплаты";
      setActionError(msg);
      if (msg.includes("insufficient_payment_balance")) {
        setShowTopUp(true);
      }
    } finally {
      setBusy(false);
    }
  }

  async function loadEarlyQuote() {
    if (!contract) return;
    try {
      const quote = await getEarlyRepaymentQuote(contract.id);
      setEarlyQuote(quote);
      if (!earlyAmount) {
        setEarlyAmount(quote.max_amount);
      }
    } catch {
      setEarlyQuote(null);
    }
  }

  async function onEarlyRepay(e: FormEvent) {
    e.preventDefault();
    if (!session || !contract) return;
    const amount = Number(earlyAmount);
    if (!(amount > 0)) return;
    if (needsTopUp(amount)) {
      setShowTopUp(true);
      setActionError(
        `Недостаточно платёжного баланса (нужно ${formatMoney(amount.toFixed(2))}). Пополните баланс.`,
      );
      return;
    }
    setBusy(true);
    setActionError(null);
    try {
      await earlyRepayFromBalance(contract.id, {
        amount: amount.toFixed(2),
        user_id: session.userId,
      });
      await load();
      await loadEarlyQuote();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Ошибка досрочного погашения";
      setActionError(msg);
      if (msg.includes("insufficient_payment_balance")) {
        setShowTopUp(true);
      }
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
          <h2>
            {app.offer_snapshot
              ? `${app.offer_snapshot.lender_name}: ${app.offer_snapshot.title}`
              : (product?.name ?? "Заявка")}
          </h2>
          <p className="muted">
            ID: <code>{app.id}</code>
          </p>
        </div>
        <span className={`status-pill status-${app.status.toLowerCase()}`}>
          {STATUS_LABEL[app.status] ?? app.status}
        </span>
      </div>

      {isConveyorActive(app.status) ? (
        <ConveyorLoader
          status={app.status}
          productCode={
            product?.code ?? app.offer_snapshot?.product_code ?? null
          }
          productType={
            product?.product_type ?? app.offer_snapshot?.product_type ?? null
          }
        />
      ) : null}

      {app.offer_snapshot ? (
        <div className="offer-snapshot-box">
          <h3 className="profile-section-title">Предложение на момент подачи</h3>
          <dl className="detail-grid">
            <div>
              <dt>Продукт</dt>
              <dd>{app.offer_snapshot.product_name}</dd>
            </div>
            <div>
              <dt>Описание продукта</dt>
              <dd>{app.offer_snapshot.product_description}</dd>
            </div>
            <div>
              <dt>Лимиты продукта</dt>
              <dd>
                {formatMoney(app.offer_snapshot.product_min_amount)} –{" "}
                {formatMoney(app.offer_snapshot.product_max_amount)}
                {" · "}
                {app.offer_snapshot.product_min_term}–
                {app.offer_snapshot.product_max_term}{" "}
                {app.offer_snapshot.product_term_unit === "DAY" ? "дн." : "мес."}
              </dd>
            </div>
            <div>
              <dt>Ставка продукта</dt>
              <dd>
                {formatRate(app.offer_snapshot.product_min_annual_rate)}–
                {formatRate(app.offer_snapshot.product_max_annual_rate)}%
              </dd>
            </div>
            <div>
              <dt>Банк / МФО</dt>
              <dd>{app.offer_snapshot.lender_name}</dd>
            </div>
            <div>
              <dt>Предложение</dt>
              <dd>{app.offer_snapshot.title}</dd>
            </div>
            <div>
              <dt>Ставка предложения</dt>
              <dd>
                {formatRate(app.offer_snapshot.rate_from)}–
                {formatRate(app.offer_snapshot.rate_to)}%
              </dd>
            </div>
            <div>
              <dt>Лимиты предложения</dt>
              <dd>
                {formatMoney(app.offer_snapshot.amount_from)} –{" "}
                {formatMoney(app.offer_snapshot.amount_to)}
                {" · "}
                {app.offer_snapshot.term_from}–{app.offer_snapshot.term_to}{" "}
                {app.offer_snapshot.term_unit === "DAY" ? "дн." : "мес."}
              </dd>
            </div>
            {app.offer_snapshot.note ? (
              <div className="full">
                <dt>Описание предложения</dt>
                <dd>{app.offer_snapshot.note}</dd>
              </div>
            ) : null}
          </dl>
        </div>
      ) : null}

      <dl className="detail-grid">
        <div>
          <dt>Сумма заявки</dt>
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
            <dt>
              {app.offer_snapshot?.term_unit === "DAY" ||
              product?.term_unit === "DAY"
                ? "Нагрузка за срок займа"
                : "Платёж (оценка)"}
            </dt>
            <dd>{formatMoney(app.future_monthly)}</dd>
          </div>
        ) : null}
      </dl>

      {app.decision_reasons && app.decision_reasons.length > 0 ? (
        <div className="reasons-box">
          <strong>
            {app.status === "REJECTED" || app.status === "REJECTED_BY_USER"
              ? "Причины отказа"
              : "Причины / сигналы"}
          </strong>
          <ul>
            {(app.decision_reasons_ru && app.decision_reasons_ru.length > 0
              ? app.decision_reasons_ru
              : app.decision_reasons
            ).map((r, idx) => (
              <li key={`${app.decision_reasons?.[idx] ?? r}-${idx}`}>{r}</li>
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

      {app.status === "APPROVED" ? (
        <div className="clarify-block">
          <h3>Получение денег</h3>
          <p>
            Заявка одобрена на {formatMoney(app.amount)}. Нажмите «Получить
            деньги», чтобы зачислить сумму на кредитный баланс и открыть
            договор, либо откажитесь — заявка будет аннулирована.
          </p>
          <div className="form-actions">
            <button
              type="button"
              className="btn btn-primary"
              disabled={busy}
              onClick={() => void onDisburse()}
            >
              Получить деньги
            </button>
            <button
              type="button"
              className="btn btn-ghost"
              disabled={busy}
              onClick={() => void onRefuse()}
            >
              Отказаться
            </button>
          </div>
        </div>
      ) : null}

      {app.status === "DEPOSIT_LOAN" ? (
        <div className="disburse-block">
          <h3 className="profile-section-title">Выплата и погашение</h3>
          {userBalances ? (
            <dl className="detail-grid">
              <div>
                <dt>Кредитный баланс</dt>
                <dd>{formatMoney(userBalances.balance)}</dd>
              </div>
              <div>
                <dt>Платёжный баланс</dt>
                <dd>
                  <button
                    type="button"
                    className={`balance-link${
                      Number(userBalances.payment_balance) < 0
                        ? " balance-negative"
                        : ""
                    }`}
                    onClick={() => setShowTopUp((v) => !v)}
                    title="Пополнить платёжный баланс"
                  >
                    {formatMoney(userBalances.payment_balance)}
                  </button>
                </dd>
              </div>
              {contract ? (
                <div>
                  <dt>Статус договора</dt>
                  <dd>{contract.status}</dd>
                </div>
              ) : null}
              {contract?.remaining_principal != null ? (
                <div>
                  <dt>Остаток тела</dt>
                  <dd>{formatMoney(contract.remaining_principal)}</dd>
                </div>
              ) : null}
            </dl>
          ) : null}

          {showTopUp ? (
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
              <CardTopUpForm onSuccess={onTopUp} busy={busy} />
            </div>
          ) : (
            <p className="muted">
              Форма пополнения — по клику на платёжный баланс или при нехватке
              средств для оплаты.
            </p>
          )}

          <div className="repay-tabs" role="tablist" aria-label="Погашение">
            <button
              type="button"
              role="tab"
              aria-selected={repayTab === "schedule"}
              className={`repay-tab${repayTab === "schedule" ? " is-active" : ""}`}
              onClick={() => setRepayTab("schedule")}
            >
              График
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={repayTab === "early"}
              className={`repay-tab${repayTab === "early" ? " is-active" : ""}`}
              onClick={() => setRepayTab("early")}
            >
              Частично-досрочное
            </button>
          </div>

          {repayTab === "schedule" && schedule.length > 0 ? (
            <div className="schedule-block">
              <h4>График платежей</h4>
              <div className="schedule-table-wrap">
                <table className="schedule-table">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Срок оплаты</th>
                      <th>Платёж</th>
                      <th>Штраф</th>
                      <th>Пени</th>
                      <th>К оплате</th>
                      <th>Статус</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {schedule.map((item) => {
                      const due = Number(
                        item.remaining_due ??
                          Number(item.payment_amount) -
                            Number(item.paid_amount),
                      );
                      const canPay =
                        item.status !== "PAID" &&
                        due > 0 &&
                        contract?.status === "ACTIVE";
                      const rowOverdue =
                        Boolean(item.overdue) || item.status === "OVERDUE";
                      return (
                        <tr
                          key={item.id}
                          className={
                            rowOverdue ? "schedule-row-overdue" : undefined
                          }
                        >
                          <td>{item.period_number}</td>
                          <td>{item.due_date ?? "—"}</td>
                          <td>{formatMoney(item.payment_amount)}</td>
                          <td>{formatMoney(item.fine_amount ?? "0.00")}</td>
                          <td>{formatMoney(item.penalty_amount ?? "0.00")}</td>
                          <td>{formatMoney(due.toFixed(2))}</td>
                          <td>{item.status}</td>
                          <td>
                            {canPay ? (
                              <button
                                type="button"
                                className="btn btn-primary btn-sm"
                                disabled={busy}
                                onClick={() => void onPayInstallment(item)}
                              >
                                Оплатить {formatMoney(due.toFixed(2))}
                              </button>
                            ) : null}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              <p className="muted">
                Займы (DAY): один платёж в конце срока. Кредиты (MONTH):
                аннуитетный график. Просрочка: штраф 5% + пени 0.1%/день.
              </p>
            </div>
          ) : null}

          {repayTab === "early" && contract?.status === "ACTIVE" ? (
            <div className="early-repay-block">
              <h4>Частично-досрочное погашение</h4>
              {earlyQuote ? (
                <dl className="detail-grid">
                  <div>
                    <dt>Начисленные % (с последней оплаты)</dt>
                    <dd>{formatMoney(earlyQuote.unpaid_interest)}</dd>
                  </div>
                  <div>
                    <dt>Остаток тела</dt>
                    <dd>{formatMoney(earlyQuote.remaining_principal)}</dd>
                  </div>
                  <div>
                    <dt>Максимум к погашению</dt>
                    <dd>{formatMoney(earlyQuote.max_amount)}</dd>
                  </div>
                </dl>
              ) : (
                <p className="muted">Загрузка расчёта…</p>
              )}
              <form className="stack-form" onSubmit={(e) => void onEarlyRepay(e)}>
                <label>
                  Сумма погашения
                  <input
                    type="number"
                    min="0.01"
                    step="0.01"
                    value={earlyAmount}
                    onChange={(e) => setEarlyAmount(e.target.value)}
                    required
                  />
                </label>
                <p className="muted">
                  Сначала списываются проценты с даты последней оплаты, затем
                  тело займа/кредита. График пересчитывается.
                </p>
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={busy || !earlyQuote}
                >
                  Погасить с платёжного баланса
                </button>
              </form>
            </div>
          ) : null}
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
