import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import {
  brandLabel,
  cvcLengthForBrand,
  detectBrand,
  digitsOnly,
  formatCardNumber,
  formatExpiry,
  isExpiryValid,
  luhnCheck,
  PAY_SCHEMES,
  secureProgram,
} from "../lib/luhn";
import { formatMoney } from "../lib/productDisplay";

type Props = {
  onSuccess: (amount: string) => Promise<void>;
  busy?: boolean;
};

type Step = "form" | "connecting" | "threeds" | "paying" | "done";

export function CardTopUpForm({ onSuccess, busy = false }: Props) {
  const [amount, setAmount] = useState("1000.00");
  const [pan, setPan] = useState("");
  const [expiry, setExpiry] = useState("");
  const [cvc, setCvc] = useState("");
  const [holder, setHolder] = useState("");
  const [touched, setTouched] = useState({
    pan: false,
    expiry: false,
    cvc: false,
    holder: false,
  });
  const [step, setStep] = useState<Step>("form");
  const [otp, setOtp] = useState("");
  const [otpExpected, setOtpExpected] = useState("");
  const [otpError, setOtpError] = useState("");
  const [otpAttempts, setOtpAttempts] = useState(0);
  const [phoneTail, setPhoneTail] = useState("47");
  const [showSms, setShowSms] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const timers = useRef<{ connect?: number; sms?: number }>({});

  const brand = detectBrand(pan);
  const panValid = luhnCheck(pan);
  const expiryValid = isExpiryValid(expiry);
  const cvcValid = digitsOnly(cvc).length === cvcLengthForBrand(brand);
  const holderValid = holder.trim().length >= 2;
  const amountValid = Number(amount) > 0;
  const formValid =
    panValid && expiryValid && cvcValid && holderValid && amountValid;

  const program = useMemo(() => secureProgram(brand), [brand]);
  const last4 = digitsOnly(pan).slice(-4) || "••••";

  function clearTimers() {
    if (timers.current.connect) window.clearTimeout(timers.current.connect);
    if (timers.current.sms) window.clearTimeout(timers.current.sms);
    timers.current = {};
  }

  useEffect(() => () => clearTimers(), []);

  function cancelThreeds() {
    clearTimers();
    setStep("form");
    setOtpExpected("");
    setOtp("");
    setOtpError("");
    setShowSms(false);
    setOtpAttempts(0);
  }

  function startPay(e: FormEvent) {
    e.preventDefault();
    setTouched({ pan: true, expiry: true, cvc: true, holder: true });
    if (!formValid) return;
    setLocalError(null);
    const code = String(Math.floor(100000 + Math.random() * 900000));
    setOtpExpected(code);
    setPhoneTail(String(Math.floor(10 + Math.random() * 90)));
    setOtp("");
    setOtpError("");
    setOtpAttempts(0);
    setShowSms(false);
    setStep("connecting");
    clearTimers();
    timers.current.connect = window.setTimeout(() => {
      setStep("threeds");
      timers.current.sms = window.setTimeout(() => {
        setShowSms(true);
      }, 650);
    }, 1300);
  }

  async function confirmThreeds() {
    if (digitsOnly(otp) !== otpExpected) {
      const next = otpAttempts + 1;
      setOtpAttempts(next);
      if (next >= 3) {
        setLocalError("Оплата отклонена банком");
        cancelThreeds();
        return;
      }
      setOtpError(`Неверный код · осталось попыток: ${3 - next}`);
      return;
    }
    setStep("paying");
    setOtpError("");
    try {
      await onSuccess(Number(amount).toFixed(2));
      clearTimers();
      setShowSms(false);
      setStep("done");
      setPan("");
      setExpiry("");
      setCvc("");
      setHolder("");
      setOtp("");
      setOtpExpected("");
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : "Ошибка пополнения");
      cancelThreeds();
    }
  }

  if (step === "done") {
    return (
      <div className="card-topup done">
        <p className="success-text">
          Платёжный баланс пополнен на {formatMoney(amount)}.
        </p>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={() => setStep("form")}
        >
          Пополнить ещё
        </button>
      </div>
    );
  }

  return (
    <>
      <form className="card-topup" onSubmit={startPay}>
        <h4>Пополнение платёжного баланса картой</h4>
        <p className="muted">
          Данные карты не уходят на сервер — только сумма зачисляется на
          платёжный баланс. После оплаты откроется окно 3‑D Secure.
        </p>
        <div className="pay-schemes" aria-label="Платёжные системы">
          {PAY_SCHEMES.map((s) => (
            <img
              key={s.id}
              src={s.src}
              alt={s.label}
              className={`pay-scheme${brand === s.id ? " pay-scheme-active" : ""}`}
            />
          ))}
        </div>
        <label>
          Сумма пополнения
          <input
            type="number"
            min={0.01}
            step="0.01"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            required
            disabled={step !== "form"}
          />
        </label>
        <label>
          Номер карты{brand ? ` · ${brandLabel(brand)}` : ""}
          <input
            value={formatCardNumber(pan)}
            onChange={(e) => setPan(digitsOnly(e.target.value).slice(0, 19))}
            onBlur={() => setTouched((t) => ({ ...t, pan: true }))}
            inputMode="numeric"
            autoComplete="cc-number"
            placeholder="2200 0000 0000 0000"
            required
            disabled={step !== "form"}
          />
          {touched.pan && !panValid ? (
            <span className="field-error">Неверный номер карты</span>
          ) : null}
        </label>
        <div className="card-row">
          <label>
            Срок
            <input
              value={expiry}
              onChange={(e) => setExpiry(formatExpiry(e.target.value))}
              onBlur={() => setTouched((t) => ({ ...t, expiry: true }))}
              placeholder="MM/YY"
              autoComplete="cc-exp"
              required
              disabled={step !== "form"}
            />
            {touched.expiry && !expiryValid ? (
              <span className="field-error">Неверный срок</span>
            ) : null}
          </label>
          <label>
            CVC
            <input
              value={cvc}
              onChange={(e) =>
                setCvc(digitsOnly(e.target.value).slice(0, cvcLengthForBrand(brand)))
              }
              onBlur={() => setTouched((t) => ({ ...t, cvc: true }))}
              inputMode="numeric"
              autoComplete="cc-csc"
              required
              disabled={step !== "form"}
            />
            {touched.cvc && !cvcValid ? (
              <span className="field-error">Неверный CVC</span>
            ) : null}
          </label>
        </div>
        <label>
          Имя на карте
          <input
            value={holder}
            onChange={(e) => setHolder(e.target.value.toUpperCase())}
            onBlur={() => setTouched((t) => ({ ...t, holder: true }))}
            autoComplete="cc-name"
            required
            disabled={step !== "form"}
          />
          {touched.holder && !holderValid ? (
            <span className="field-error">Укажите имя на карте</span>
          ) : null}
        </label>
        {localError ? <div className="error-box">{localError}</div> : null}
        <button
          type="submit"
          className="btn btn-primary"
          disabled={!formValid || busy || step !== "form"}
        >
          Оплатить картой
        </button>
      </form>

      {step !== "form" ? (
        <div className="threeds-backdrop" data-testid="threeds-modal" data-state={step}>
          {step === "connecting" ? (
            <div className="acs-wait" data-testid="threeds-connecting">
              <span className="acs-spinner" aria-hidden />
              <p>Связываемся с банком…</p>
              <span>Visa Secure · Mastercard Identity Check</span>
            </div>
          ) : (
            <div
              className="acs-shell"
              role="dialog"
              aria-modal="true"
              aria-labelledby="threeds-title"
              data-brand={brand || "unknown"}
            >
              <div className="acs-chrome">
                <span className="acs-lock" aria-hidden />
                <span className="acs-url" data-testid="threeds-url">
                  https://{program.host}
                </span>
              </div>
              <div className="acs-body">
                <div className="acs-brand-row">
                  <span
                    className="acs-mark"
                    data-brand={brand || "visa"}
                    aria-hidden
                  />
                  <span className="acs-program" data-testid="threeds-program">
                    {program.name}
                  </span>
                </div>
                <h2 id="threeds-title" data-testid="threeds-title">
                  Подтверждение оплаты
                </h2>
                <dl className="acs-details">
                  <div>
                    <dt>Магазин</dt>
                    <dd>FinTech Practice</dd>
                  </div>
                  <div>
                    <dt>Сумма</dt>
                    <dd data-testid="threeds-amount">{formatMoney(amount)}</dd>
                  </div>
                  <div>
                    <dt>Карта</dt>
                    <dd data-testid="threeds-card">•••• {last4}</dd>
                  </div>
                </dl>
                <p className="acs-copy">
                  Код отправлен на номер, привязанный к карте •• {phoneTail}.
                  Никому не сообщайте его.
                </p>
                <div className="field">
                  <label htmlFor="threeds-otp">Код из SMS</label>
                  <input
                    id="threeds-otp"
                    value={otp}
                    type="text"
                    inputMode="numeric"
                    maxLength={6}
                    placeholder="••••••"
                    data-testid="threeds-otp"
                    disabled={step === "paying"}
                    autoComplete="one-time-code"
                    onChange={(e) =>
                      setOtp(digitsOnly(e.target.value).slice(0, 6))
                    }
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        void confirmThreeds();
                      }
                    }}
                  />
                  {otpError ? (
                    <p className="field-error" data-testid="threeds-otp-error">
                      {otpError}
                    </p>
                  ) : null}
                </div>
                <div className="threeds-actions">
                  <button
                    type="button"
                    className="btn btn-ghost acs-cancel"
                    data-testid="threeds-cancel"
                    disabled={step === "paying"}
                    onClick={cancelThreeds}
                  >
                    Отмена
                  </button>
                  <button
                    type="button"
                    className="btn btn-primary acs-confirm"
                    data-testid="threeds-confirm"
                    disabled={step === "paying" || digitsOnly(otp).length !== 6}
                    onClick={() => void confirmThreeds()}
                  >
                    {step === "paying" ? "Обработка…" : "Подтвердить"}
                  </button>
                </div>
                <p className="acs-foot">Защищено {program.name}</p>
              </div>
            </div>
          )}
        </div>
      ) : null}

      {showSms && step === "threeds" ? (
        <aside
          className="sms-toast"
          data-testid="threeds-otp-hint"
          data-otp={otpExpected}
        >
          <p className="sms-from">Банк</p>
          <p className="sms-body">
            Код: <strong>{otpExpected}</strong> для оплаты в FinTech Practice.
            Никому не сообщайте.
          </p>
        </aside>
      ) : null}
    </>
  );
}
