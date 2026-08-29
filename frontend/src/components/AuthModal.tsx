import { useEffect, useState, type FormEvent } from "react";
import {
  loginUser,
  recoverUser,
  registerUser,
  type UserOut,
} from "../api/users";
import { logger } from "../lib/logger";
import {
  sessionFromUser,
  setSession,
  type Session,
} from "../lib/session";

type AuthTab = "login" | "register" | "recover";

type Props = {
  open: boolean;
  onClose: () => void;
  onAuthenticated: (session: Session) => void;
};

export function AuthModal({ open, onClose, onAuthenticated }: Props) {
  const [tab, setTab] = useState<AuthTab>("login");
  const [email, setEmail] = useState("");
  const [secretCode, setSecretCode] = useState("");
  const [fullName, setFullName] = useState("");
  const [age, setAge] = useState("35");
  const [income, setIncome] = useState("100000.00");
  const [obligations, setObligations] = useState("0.00");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [shownSecret, setShownSecret] = useState<string | null>(null);
  const [pendingUser, setPendingUser] = useState<UserOut | null>(null);

  useEffect(() => {
    if (!open) return;
    setTab("login");
    setEmail("");
    setSecretCode("");
    setFullName("");
    setAge("35");
    setIncome("100000.00");
    setObligations("0.00");
    setError(null);
    setSubmitting(false);
    setShownSecret(null);
    setPendingUser(null);
  }, [open]);

  if (!open) return null;

  function finishWithUser(user: UserOut) {
    const session = sessionFromUser(user);
    setSession(session);
    logger.info("ui_session_started", {
      userId: user.id,
      clientId: user.client_id,
    });
    onAuthenticated(session);
  }

  async function handleLogin(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await loginUser({
        email: email.trim(),
        secret_code: secretCode.trim(),
      });
      logger.info("ui_login_ok", { userId: res.user.id });
      finishWithUser(res.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось войти");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRegister(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await registerUser({
        email: email.trim(),
        full_name: fullName.trim(),
        age: Number(age),
        income: income.trim(),
        obligations: obligations.trim(),
      });
      logger.info("ui_register_ok", {
        userId: res.user.id,
        clientId: res.client_id,
      });
      setPendingUser(res.user);
      setShownSecret(res.secret_code);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось зарегистрироваться");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRecover(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await recoverUser({ email: email.trim() });
      logger.info("ui_recover_ok", { userId: res.user.id });
      setPendingUser(res.user);
      setShownSecret(res.secret_code);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось восстановить доступ");
    } finally {
      setSubmitting(false);
    }
  }

  function confirmSecretAndProceed() {
    if (!pendingUser) return;
    finishWithUser(pendingUser);
  }

  return (
    <div className="modal-overlay" role="presentation" onClick={onClose}>
      <div
        className="modal-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="auth-modal-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-head">
          <h2 id="auth-modal-title">Вход для оформления</h2>
          <button
            type="button"
            className="modal-close"
            onClick={onClose}
            aria-label="Закрыть"
          >
            ×
          </button>
        </div>

        {shownSecret ? (
          <div className="auth-secret-step">
            <p className="panel-lead">
              Сохраните код — он понадобится для входа.
            </p>
            <div className="secret-code-box" aria-live="polite">
              <span className="secret-code-label">Ваш секретный код</span>
              <code className="secret-code-value">{shownSecret}</code>
            </div>
            {error ? <div className="error-box">{error}</div> : null}
            <div className="form-actions">
              <button
                type="button"
                className="btn"
                onClick={confirmSecretAndProceed}
              >
                Код сохранён — продолжить
              </button>
              <button type="button" className="btn btn-ghost" onClick={onClose}>
                Отмена
              </button>
            </div>
          </div>
        ) : (
          <>
            <div className="auth-tabs" role="tablist" aria-label="Способ входа">
              <button
                type="button"
                role="tab"
                aria-selected={tab === "login"}
                className={`auth-tab${tab === "login" ? " auth-tab--active" : ""}`}
                onClick={() => {
                  setTab("login");
                  setError(null);
                }}
              >
                Вход
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={tab === "register"}
                className={`auth-tab${tab === "register" ? " auth-tab--active" : ""}`}
                onClick={() => {
                  setTab("register");
                  setError(null);
                }}
              >
                Регистрация
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={tab === "recover"}
                className={`auth-tab${tab === "recover" ? " auth-tab--active" : ""}`}
                onClick={() => {
                  setTab("recover");
                  setError(null);
                }}
              >
                Восстановление
              </button>
            </div>

            {tab === "login" ? (
              <form onSubmit={handleLogin}>
                <div className="form-grid">
                  <div className="form-field full">
                    <label htmlFor="auth_email">Email</label>
                    <input
                      id="auth_email"
                      type="email"
                      required
                      autoComplete="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                    />
                  </div>
                  <div className="form-field full">
                    <label htmlFor="auth_secret">Секретный код</label>
                    <input
                      id="auth_secret"
                      type="text"
                      required
                      autoComplete="one-time-code"
                      value={secretCode}
                      onChange={(e) => setSecretCode(e.target.value)}
                    />
                  </div>
                </div>
                {error ? <div className="error-box">{error}</div> : null}
                <div className="form-actions">
                  <button type="submit" className="btn" disabled={submitting}>
                    {submitting ? "Вход…" : "Войти"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost"
                    onClick={onClose}
                    disabled={submitting}
                  >
                    Отмена
                  </button>
                </div>
              </form>
            ) : null}

            {tab === "register" ? (
              <form onSubmit={handleRegister}>
                <div className="form-grid">
                  <div className="form-field full">
                    <label htmlFor="reg_email">Email</label>
                    <input
                      id="reg_email"
                      type="email"
                      required
                      autoComplete="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                    />
                  </div>
                  <div className="form-field full">
                    <label htmlFor="reg_full_name">ФИО</label>
                    <input
                      id="reg_full_name"
                      type="text"
                      required
                      minLength={1}
                      maxLength={256}
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                    />
                  </div>
                  <div className="form-field">
                    <label htmlFor="reg_age">Возраст</label>
                    <input
                      id="reg_age"
                      type="number"
                      required
                      min={0}
                      max={150}
                      value={age}
                      onChange={(e) => setAge(e.target.value)}
                    />
                  </div>
                  <div className="form-field">
                    <label htmlFor="reg_income">Доход</label>
                    <input
                      id="reg_income"
                      type="text"
                      required
                      value={income}
                      onChange={(e) => setIncome(e.target.value)}
                    />
                  </div>
                  <div className="form-field full">
                    <label htmlFor="reg_obligations">Обязательства</label>
                    <input
                      id="reg_obligations"
                      type="text"
                      required
                      value={obligations}
                      onChange={(e) => setObligations(e.target.value)}
                    />
                  </div>
                </div>
                {error ? <div className="error-box">{error}</div> : null}
                <div className="form-actions">
                  <button type="submit" className="btn" disabled={submitting}>
                    {submitting ? "Регистрация…" : "Зарегистрироваться"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost"
                    onClick={onClose}
                    disabled={submitting}
                  >
                    Отмена
                  </button>
                </div>
              </form>
            ) : null}

            {tab === "recover" ? (
              <form onSubmit={handleRecover}>
                <p className="panel-lead">
                  Мы вышлем новый секретный код (в учебном стенде — покажем на
                  экране).
                </p>
                <div className="form-grid">
                  <div className="form-field full">
                    <label htmlFor="rec_email">Email</label>
                    <input
                      id="rec_email"
                      type="email"
                      required
                      autoComplete="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                    />
                  </div>
                </div>
                {error ? <div className="error-box">{error}</div> : null}
                <div className="form-actions">
                  <button type="submit" className="btn" disabled={submitting}>
                    {submitting ? "Восстановление…" : "Восстановить доступ"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost"
                    onClick={onClose}
                    disabled={submitting}
                  >
                    Отмена
                  </button>
                </div>
              </form>
            ) : null}
          </>
        )}
      </div>
    </div>
  );
}
