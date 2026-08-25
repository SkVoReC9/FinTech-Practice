type Props = {
  applicationId?: string;
  onBack: () => void;
};

export function ApplicationAccepted({ applicationId, onBack }: Props) {
  return (
    <section className="panel accepted" aria-live="polite">
      <h2>Приняли вашу заявку, ожидайте</h2>
      <p>Заявка создана и ожидает обработки. Решение появится позже.</p>
      {applicationId ? (
        <p className="accepted-id">
          ID заявки: <code>{applicationId}</code>
        </p>
      ) : null}
      <div className="form-actions" style={{ justifyContent: "center" }}>
        <button type="button" className="btn btn-ghost" onClick={onBack}>
          На главную
        </button>
      </div>
    </section>
  );
}
