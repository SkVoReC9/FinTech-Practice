import { Link } from "react-router-dom";

type Props = {
  applicationId?: string;
  onBack: () => void;
};

export function ApplicationAccepted({ applicationId, onBack }: Props) {
  return (
    <section className="panel accepted" aria-live="polite">
      <h2>Приняли вашу заявку, ожидайте</h2>
      <p>
        Заявка отправлена в кредитный конвейер. Статус будет меняться асинхронно —
        следите в личном кабинете.
      </p>
      {applicationId ? (
        <p className="accepted-id">
          ID заявки: <code>{applicationId}</code>
        </p>
      ) : null}
      <div className="form-actions" style={{ justifyContent: "center" }}>
        {applicationId ? (
          <Link
            to={`/profile/applications/${applicationId}`}
            className="btn btn-primary"
          >
            Открыть в личном кабинете
          </Link>
        ) : null}
        <button type="button" className="btn btn-ghost" onClick={onBack}>
          На главную
        </button>
      </div>
    </section>
  );
}
