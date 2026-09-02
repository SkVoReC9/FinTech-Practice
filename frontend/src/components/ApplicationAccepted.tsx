import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getApplication, type ApplicationOut } from "../api/applications";
import { listProducts } from "../api/products";
import {
  ConveyorLoader,
  isConveyorActive,
} from "./ConveyorLoader";

type Props = {
  applicationId?: string;
  onBack: () => void;
};

const STATUS_LABEL: Record<string, string> = {
  APPROVED: "Одобрена",
  REJECTED: "Отклонена",
  CLARIFICATION: "Нужны документы",
  PENDING_DOCUMENTS: "Документы по ипотеке",
  DEPOSIT_LOAN: "Деньги выданы",
};

const POLL_MS = 2000;

export function ApplicationAccepted({ applicationId, onBack }: Props) {
  const [app, setApp] = useState<ApplicationOut | null>(null);
  const [productMeta, setProductMeta] = useState<{
    code: string;
    product_type: string;
  } | null>(null);

  useEffect(() => {
    if (!applicationId) return;
    let cancelled = false;
    const tick = async () => {
      try {
        const data = await getApplication(applicationId);
        if (cancelled) return;
        setApp(data);
        const products = await listProducts();
        if (cancelled) return;
        const p = products.find((x) => x.id === data.product_id);
        if (p) setProductMeta({ code: p.code, product_type: p.product_type });
      } catch {
        /* keep waiting */
      }
    };
    void tick();
    const t = window.setInterval(() => void tick(), POLL_MS);
    return () => {
      cancelled = true;
      window.clearInterval(t);
    };
  }, [applicationId]);

  const status = app?.status ?? "SUBMITTED";
  const waiting = !app || isConveyorActive(status);
  const doneLabel = STATUS_LABEL[status];

  return (
    <section className="panel accepted" aria-live="polite">
      {waiting ? (
        <>
          <ConveyorLoader
            status={status}
            productCode={
              productMeta?.code ?? app?.offer_snapshot?.product_code
            }
            productType={
              productMeta?.product_type ?? app?.offer_snapshot?.product_type
            }
          />
          {applicationId ? (
            <p className="accepted-id muted">
              ID заявки: <code>{applicationId}</code>
            </p>
          ) : null}
        </>
      ) : (
        <>
          <h2>
            {doneLabel
              ? `Готово: ${doneLabel}`
              : "Заявка обработана"}
          </h2>
          <p>
            Конвейер завершил этап. Откройте заявку в личном кабинете, чтобы
            продолжить.
          </p>
          {applicationId ? (
            <p className="accepted-id">
              ID заявки: <code>{applicationId}</code>
            </p>
          ) : null}
        </>
      )}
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
