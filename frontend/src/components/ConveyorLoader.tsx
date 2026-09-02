import { useEffect, useState } from "react";

const CREDIT_TIPS = [
  "Сравнивайте полную стоимость кредита (ПСК), а не только ставку «от».",
  "Досрочное погашение с уменьшением срока обычно экономит больше процентов.",
  "Не берите займ «до зарплаты», если можете закрыть кассовый разрыв без него.",
  "Для кредита полезно, чтобы платежи по всем обязательствам были ниже 30–40% дохода.",
  "Рефинансирование имеет смысл, если новая ставка заметно ниже и нет больших комиссий.",
  "Ипотека: сначала посчитайте ежемесячный платёж вместе с ЖКУ и страховкой.",
  "Автокредит: ОСАГО и КАСКО увеличивают стоимость владения — заложите их в бюджет.",
  "Кредитная карта: льготный период работает только если успеть погасить весь долг вовремя.",
  "Не подписывайте договор, пока не проверите сумму, срок, ставку и график платежей.",
  "Если банк просит дополнительные документы — это часто шанс на одобрение, а не отказ.",
  "Храните выписки и чеки по платежам: при споре они помогают быстрее разобраться.",
  "Менять условия заявки после одобрения может запустить пересмотр решения.",
];

const STATUS_HINT: Record<string, string> = {
  SUBMITTED: "Заявка принята, готовим проверку…",
  IN_CHECK: "Проверяем анкету и документы…",
  SCORING: "Считаем скоринг и подбираем условия…",
};

const ROTATE_MS = 3500;

type Props = {
  status: string;
  /** retained for call-sites; tips are product-agnostic */
  productCode?: string | null;
  productType?: string | null;
};

export function ConveyorLoader({ status }: Props) {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    setIndex(0);
    const t = window.setInterval(() => {
      setIndex((i) => (i + 1) % CREDIT_TIPS.length);
    }, ROTATE_MS);
    return () => window.clearInterval(t);
  }, []);

  const tip = CREDIT_TIPS[index % CREDIT_TIPS.length];
  const hint = STATUS_HINT[status] ?? "Обрабатываем заявку…";

  return (
    <div className="conveyor-loader" aria-live="polite" data-testid="conveyor-loader">
      <div className="conveyor-loader-spin" aria-hidden />
      <h3 className="conveyor-loader-title">Идёт кредитный конвейер</h3>
      <p className="conveyor-loader-hint">{hint}</p>
      <div className="conveyor-offer-card" key={`tip-${index}`}>
        <p className="conveyor-offer-eyebrow">Совет, пока ждёте</p>
        <p className="conveyor-offer-title">{tip}</p>
      </div>
    </div>
  );
}

export function isConveyorActive(status: string): boolean {
  return status === "SUBMITTED" || status === "IN_CHECK" || status === "SCORING";
}
